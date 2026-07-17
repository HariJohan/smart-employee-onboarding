import json
import boto3
import os

dynamodb = boto3.resource('dynamodb')
TABLE_NAME = os.environ.get('TABLE_NAME', 'EmployeeOnboarding')

def lambda_handler(event, context):
    # 1. IMMEDIATE CORS PREFLIGHT HANDLING
    request_context = event.get('requestContext', {})
    http_method = request_context.get('http', {}).get('method', '')
    
    if http_method == 'OPTIONS' or event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization'
            },
            'body': json.dumps({'message': 'Preflight OK'})
        }

    try:
        table = dynamodb.Table(TABLE_NAME)
        
        # Scan table to fetch all employee records
        response = table.scan()
        items = response.get('Items', [])
        
        processed_employees = []
        for item in items:
            docs = item.get('documents', {})
            workflow = item.get('workflow_status', {})
            
            # Dynamic calculation based on uploaded files
            uploaded_count = sum(1 for v in docs.values() if v == 'uploaded')
            overall_percentage = int((uploaded_count / 3) * 100) if uploaded_count < 3 else 100
            
            processed_employees.append({
                'employee_id': item.get('employee_id'),
                'name': item.get('name'),
                'email': item.get('email'),
                'department': item.get('department'),
                'role': item.get('role'),
                'manager': item.get('manager', 'Not Assigned'),
                'joining_date': item.get('joining_date', 'TBD'),
                'employment_type': item.get('employment_type', 'Full-Time'),
                'status': item.get('status', 'Unknown'),
                'overall_progress': f"{overall_percentage}%",
                'stages': {
                    'document_collection': workflow.get('document_collection', 'PENDING'),
                    'it_provisioning': workflow.get('it_provisioning', 'PENDING'),
                    'policy_signoff': workflow.get('policy_signoff', 'PENDING'),
                    'manager_intro': workflow.get('manager_intro', 'PENDING')
                }
            })
            
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization'
            },
            'body': json.dumps(processed_employees)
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