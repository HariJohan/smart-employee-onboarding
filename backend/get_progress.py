import json
import boto3
import os

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('TABLE_NAME', 'EmployeeOnboarding')

def lambda_handler(event, context):
    try:
        path_params = event.get('pathParameters') or {}
        employee_id = path_params.get('id')
        
        if not employee_id:
            query_params = event.get('queryStringParameters') or {}
            employee_id = query_params.get('id')
            
        if not employee_id:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization'
                },
                'body': json.dumps({'error': 'Missing employee ID parameter.'})
            }
            
        table = dynamodb.Table(TABLE_NAME)
        response = table.get_item(Key={'employee_id': employee_id})
        item = response.get('Item')
        
        if not item:
            return {
                'statusCode': 404,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*',
                    'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                    'Access-Control-Allow-Headers': 'Content-Type,Authorization'
                },
                'body': json.dumps({'error': 'Employee profile not found.'})
            }
            
        docs = item.get('documents', {})
        workflow = item.get('workflow_status', {})
        current_status = item.get('status', 'Onboarding Started')
        
        # DYNAMIC DYNAMODB LOOKUP RULES (No more hardcoded PENDING states!)
        stages = {
            "document_collection": workflow.get('document_collection', 'PENDING'),
            "it_provisioning": workflow.get('it_provisioning', 'PENDING'),
            "policy_signoff": workflow.get('policy_signoff', 'PENDING'),
            "manager_intro": workflow.get('manager_intro', 'PENDING')
        }
        
        # If the overall lifecycle field says "Day 1 Ready", force everything to catch up visually
        if current_status == "Day 1 Ready":
            stages = {k: "COMPLETE" for k in stages.keys()}
        
        # Calculate granular progress based on workflow completion states
        completed_stages = sum(1 for v in stages.values() if v == 'COMPLETE')
        overall_percentage = int((completed_stages / 4) * 100)
        
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization'
            },
            'body': json.dumps({
                'employee_id': employee_id,
                'name': item.get('name'),
                'email': item.get('email'),
                'department': item.get('department'),
                'role': item.get('role'),
                'overall_progress': f"{overall_percentage}%",
                'stages': stages,
                'documents_uploaded': docs
            })
        }
    except Exception as e:
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization'
            },
            'body': json.dumps({'error': str(e)})
        }