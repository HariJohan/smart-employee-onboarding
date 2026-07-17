import json
import boto3
import os

dynamodb = boto3.resource('dynamodb')

def lambda_handler(event, context):
    employee_id = event.get('employee_id')
    table = dynamodb.Table(os.environ.get('TABLE_NAME', 'EmployeeOnboarding'))
    
    # FIXED: Aliased 'status' using ExpressionAttributeNames
    table.update_item(
        Key={'employee_id': employee_id},
        UpdateExpression="SET #status_attr = :s, workflow_status.policy_signoff = :complete",
        ExpressionAttributeNames={
            '#status_attr': 'status'
        },
        ExpressionAttributeValues={
            ':s': 'Policies Signed Off',
            ':complete': 'COMPLETE'
        }
    )
    return event