import boto3
import datetime
import json
import os
import requests

# Hardcoded pricing approximations (us-east-1) to keep the script lightweight
EC2_COST_PER_MONTH = 8.50      # Approx monthly spend for a t2.micro or t3.micro
EBS_COST_PER_GB_MONTH = 0.10   # Standard gp2/gp3 generic approximation per GB
EIP_COST_PER_MONTH = 3.60      # ~$0.005 per hour per unattached EIP

def get_idle_ec2s(ec2_client, cw_client):
    """
    Find EC2 instances where average CPU utilization has been strictly under 2% for the last 7 days.
    """
    idle_instances = []
    
    # We only care about instances that are currently running
    response = ec2_client.describe_instances(Filters=[{'Name': 'instance-state-name', 'Values': ['running']}])
    
    end_time = datetime.datetime.utcnow()
    start_time = end_time - datetime.timedelta(days=7)
    
    for reservation in response.get('Reservations', []):
        for instance in reservation.get('Instances', []):
            instance_id = instance['InstanceId']
            
            # Fetch CPU metrics for the last 7 days from CloudWatch
            metrics = cw_client.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='CPUUtilization',
                Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=3600 * 24, # Daily datapoints
                Statistics=['Average']
            )
            
            datapoints = metrics.get('Datapoints', [])
            if not datapoints:
                continue
                
            # Calculate the overall average over the 7-day period
            avg_cpu = sum(d['Average'] for d in datapoints) / len(datapoints)
            
            if avg_cpu < 2.0:
                idle_instances.append(instance_id)
                
    return idle_instances

def get_orphaned_ebs(ec2_client):
    """
    Find EBS Volumes with the status 'available' (unattached to any EC2 instance).
    """
    orphaned_volumes = []
    total_size_gb = 0
    
    paginator = ec2_client.get_paginator('describe_volumes')
    for page in paginator.paginate(Filters=[{'Name': 'status', 'Values': ['available']}]):
        for volume in page['Volumes']:
            orphaned_volumes.append(volume['VolumeId'])
            total_size_gb += volume['Size']
            
    return orphaned_volumes, total_size_gb

def get_drifting_eips(ec2_client):
    """
    Find Elastic IPs allocated to the account but not associated with any active network interface.
    """
    drifting_ips = []
    
    response = ec2_client.describe_addresses()
    for address in response.get('Addresses', []):
        # If there's no AssociationId, the EIP is not attached to any resource
        if 'AssociationId' not in address and 'NetworkInterfaceId' not in address:
            drifting_ips.append(address.get('PublicIp'))
            
    return drifting_ips

def lambda_handler(event, context):
    """
    AWS Lambda entry point for the Cloud Cost Optimization Script
    """
    ec2_client = boto3.client('ec2')
    cw_client = boto3.client('cloudwatch')
    
    # 1. Scanners Find Dead Weight
    idle_ec2s = get_idle_ec2s(ec2_client, cw_client)
    orphaned_volumes, orphaned_ebs_size = get_orphaned_ebs(ec2_client)
    drifting_eips = get_drifting_eips(ec2_client)
    
    # 2. Lift Engine calculates estimated monthly savings
    wasted_ec2_cost = len(idle_ec2s) * EC2_COST_PER_MONTH
    wasted_ebs_cost = orphaned_ebs_size * EBS_COST_PER_GB_MONTH
    wasted_eip_cost = len(drifting_eips) * EIP_COST_PER_MONTH
    
    total_savings = wasted_ec2_cost + wasted_ebs_cost + wasted_eip_cost
    
    # 3. Notification Payload
    message = (
        f"🚀 Cloud Cost Audit Complete: Found {len(orphaned_volumes)} orphaned EBS volumes, "
        f"{len(idle_ec2s)} idle EC2 instance(s), and {len(drifting_eips)} drifting Elastic IPs. "
        f"Shedding this dead weight will save us ${total_savings:.2f} this month."
    )
    
    print(message)
    
    webhook_url = os.environ.get('WEBHOOK_URL')
    if webhook_url:
        payload = {"text": message}
        headers = {'Content-Type': 'application/json'}
        try:
            response = requests.post(webhook_url, json=payload, headers=headers)
            response.raise_for_status()
            print("Successfully fired webhook.")
        except Exception as e:
            print(f"Failed to post to webhook: {e}")
    else:
        print("Note: WEBHOOK_URL environment variable is missing; skipped webhook notification.")
        
    return {
        "statusCode": 200,
        "body": json.dumps({
            "message": message,
            "savings": total_savings,
            "idle_ec2s": idle_ec2s,
            "orphaned_volumes": orphaned_volumes,
            "drifting_eips": drifting_eips
        })
    }

if __name__ == "__main__":
    lambda_handler({}, None)
