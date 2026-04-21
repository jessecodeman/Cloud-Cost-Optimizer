import os
import json

# We must set fake AWS credentials BEFORE importing moto to ensure boto3 doesn't complain
os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
os.environ['AWS_SECURITY_TOKEN'] = 'testing'
os.environ['AWS_SESSION_TOKEN'] = 'testing'
os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'

from moto import mock_aws
import boto3

@mock_aws
def run_simulation():
    print("🌍 Initializing Cloud Simulation Environment...")
    
    ec2 = boto3.client('ec2', region_name='us-east-1')

    print("🛸 Deploying dummy 'Dead Weight' into the simulation...")
    # Create two orphaned EBS volumes (unattached)
    ec2.create_volume(AvailabilityZone='us-east-1a', Size=50, VolumeType='gp2') 
    ec2.create_volume(AvailabilityZone='us-east-1a', Size=100, VolumeType='gp3') 
    
    # Create two unattached Elastic IPs
    ec2.allocate_address(Domain='vpc')
    ec2.allocate_address(Domain='vpc')

    print("✅ Simulation Environment Ready. Launching AWS Scanner...\n")
    print("=" * 60)
    
    # Import and run the main script!
    import main
    response = main.lambda_handler({}, None)
    
    print("=" * 60)
    print("🏁 Simulation Complete. Final AWS Lambda JSON Output:")
    print(json.dumps(json.loads(response['body']), indent=4))

if __name__ == '__main__':
    run_simulation()
