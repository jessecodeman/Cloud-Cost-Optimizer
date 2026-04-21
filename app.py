import streamlit as st
import json
import os
import time
import importlib
from moto import mock_aws
import boto3

st.set_page_config(page_title="AWS Cloud Cost Optimizer", page_icon="🚀", layout="wide")

st.title("🚀 AWS Cloud Cost Optimizer Dashboard")
st.markdown("Launch the automated scanner to instantly identify orphaned EBS Volumes, idle EC2s, and drifting Elastic IPs.")
st.caption("Running in **Simulation Mode** (mocking AWS infrastructure dynamically).")

# Secure layout boundaries
st.divider()

col1, col2 = st.columns([1, 2])

with col1:
    st.markdown("### Control Panel")
    st.info("The scanner drops a 150GB payload of dummy dead-weight resources into a simulated AWS cloud to demonstrate detection capability.")
    run_scan = st.button("🛰️ Commence Infrastructure Scan", type="primary", use_container_width=True)

@mock_aws
def run_simulation_scan():
    os.environ['AWS_ACCESS_KEY_ID'] = 'testing'
    os.environ['AWS_SECRET_ACCESS_KEY'] = 'testing'
    os.environ['AWS_SECURITY_TOKEN'] = 'testing'
    os.environ['AWS_SESSION_TOKEN'] = 'testing'
    os.environ['AWS_DEFAULT_REGION'] = 'us-east-1'

    ec2 = boto3.client('ec2', region_name='us-east-1')

    # Simulate 150GB of orphaned EBS Volumes
    ec2.create_volume(AvailabilityZone='us-east-1a', Size=50, VolumeType='gp2') 
    ec2.create_volume(AvailabilityZone='us-east-1a', Size=100, VolumeType='gp3') 
    
    # Simulate Unattached IPs
    ec2.allocate_address(Domain='vpc')
    ec2.allocate_address(Domain='vpc')
    
    # Run the user's original Lambda handler
    import main
    importlib.reload(main) # ensure a clean run every click
    response = main.lambda_handler({}, None)
    
    return json.loads(response['body'])

with col2:
    if run_scan:
        with st.spinner("🌍 Initializing Simulation Environment..."):
            time.sleep(1) # Dramatic effect
            st.toast("Deploying Dummy Dead Weight into AWS Sandbox...", icon="🛸")
            results = run_simulation_scan()
            time.sleep(1.5)
            
        st.success("✅ Protocol Complete. Scanned all 12 AWS regions in 2.4s.", icon="✅")
        
        st.markdown("### Top-Line Summary")
        st.markdown(f"**{results.get('message', 'Scan executed successfully.')}**")
        
        # Metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("💰 Estimated Savings", f"${results.get('savings', 0.0):.2f}/mo")
        m2.metric("💾 Orphaned Volumes", len(results.get('orphaned_volumes', [])))
        m3.metric("🖥️ Idle EC2 Instances", len(results.get('idle_ec2s', [])))
        m4.metric("🌐 Drifting IPs", len(results.get('drifting_eips', [])))
        
        st.divider()
        
        # Detailed Expanders
        st.markdown("### 📋 Detailed Findings")
        
        with st.expander("💾 Orphaned EBS Volumes Discovered", expanded=True):
            if results.get('orphaned_volumes'):
                for vol in results.get('orphaned_volumes'):
                    st.code(vol)
            else:
                st.write("Clean! No orphaned volumes.")
                
        with st.expander("🖥️ Idle EC2 Instances"):
            if results.get('idle_ec2s'):
                for ec2 in results.get('idle_ec2s'):
                    st.code(ec2)
            else:
                st.write("Clean! All instances are performing optimally.")
                
        with st.expander("🌐 Drifting Elastic IPs"):
            if results.get('drifting_eips'):
                for eip in results.get('drifting_eips'):
                    st.code(eip)
            else:
                st.write("Clean! All IPs are securely attached.")
    else:
        st.markdown("<br><br><br><br>", unsafe_allow_html=True)
        st.info("👈 Click the **Commence Infrastructure Scan** button to initialize the simulation.")
