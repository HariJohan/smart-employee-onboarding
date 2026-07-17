import json
import boto3
import os

dynamodb = boto3.resource('dynamodb')
ses = boto3.client('ses')

def lambda_handler(event, context):
    employee_id = event.get('employee_id')
    email = event.get('email')
    table = dynamodb.Table(os.environ.get('TABLE_NAME', 'EmployeeOnboarding'))
    
    response = table.get_item(Key={'employee_id': employee_id})
    item = response.get('Item', {})
    name = item.get('name', 'Employee')
    manager = item.get('manager', 'Your Manager')
    
    # FIXED: Aliased 'status' using ExpressionAttributeNames
    table.update_item(
        Key={'employee_id': employee_id},
        UpdateExpression="SET #status_attr = :s, workflow_status.manager_intro = :complete",
        ExpressionAttributeNames={
            '#status_attr': 'status'
        },
        ExpressionAttributeValues={
            ':s': 'Day 1 Ready',
            ':complete': 'COMPLETE'
        }
    )
    
    subject = "Welcome to Day 1! 🚀"
    body_text = f"Hi {name},\n\nAll systems are clear! Your provisioning, documentation, and policy approvals are verified. You are officially Day 1 Ready. Your reporting manager, {manager}, has been notified.\n\nSee you on the team!\nHR Team"
    
    try:
        ses.send_email(
            Source=os.environ['SES_FROM_EMAIL'],
            Destination={'ToAddresses': [email]},
            Message={
                'Subject': {'Data': subject},
                'Body': {'Text': {'Data': body_text}}
            }
        )
    except Exception as e:
        print(f"Day 1 welcome email failed: {e}")
        
    return event