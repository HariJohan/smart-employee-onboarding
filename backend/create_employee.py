import json
import boto3
import os
import secrets
import string
import random
from datetime import datetime

dynamodb = boto3.resource('dynamodb')
cognito = boto3.client('cognito-idp')
ses = boto3.client('ses')
stepfunctions = boto3.client('stepfunctions')

def generate_short_employee_id():
    """Generates a structured, easy-to-remember ID like EMP-26-001"""
    # 1. Get the last two digits of the current year (e.g., '26')
    year_short = datetime.now().strftime('%y')
    
    # 2. Generate a random number between 1 and 999
    random_num = random.randint(1, 999)
    
    # 3. Format with leading zeros to guarantee it is always 3 digits (e.g., 5 becomes '005')
    sequence_str = f"{random_num:03d}"
    
    # 4. Combine into exact required format
    return f"EMP-{year_short}-{sequence_str}"

def generate_temp_password(length=12):
    """Generates a secure temporary password meeting standard Cognito complexity rules."""
    alpha_lower = string.ascii_lowercase
    alpha_upper = string.ascii_uppercase
    digits = string.digits
    special = "@#$%&*!"
    
    # Ensure password contains at least one of each required type
    password = [
        secrets.choice(alpha_lower),
        secrets.choice(alpha_upper),
        secrets.choice(digits),
        secrets.choice(special)
    ]
    
    all_chars = alpha_lower + alpha_upper + digits + special
    password += [secrets.choice(all_chars) for _ in range(length - 4)]
    
    # Shuffle to prevent predictable sequencing
    secrets.SystemRandom().shuffle(password)
    return "".join(password)

def send_welcome_email(name, email, employee_id, temp_password):
    """Sends a single unified welcome email containing credentials and portal link via SES."""
    subject = "Welcome aboard! Your Onboarding Credentials 🎉"
    
    # Fallback placeholder if the environment variable hasn't been mapped yet
    portal_url = os.environ.get('PORTAL_URL', 'https://your-s3-bucket-url/portal1.html')
    
    body_text = f"""Hi {name},

Welcome to the team! Your employee profile has been initialized successfully.

Please use the link and credentials below to access your onboarding workspace:

Portal Link:        {portal_url}

-------------------------------------------------------
Employee ID:       {employee_id}
Username / Email:  {email}
Temporary Password: {temp_password}
-------------------------------------------------------

Note: Ensure you keep your Employee ID handy, as you will use it along with your password to log into the New Hire Portal and track your progress.

Best regards,
HR Operations Team"""
    
    try:
        ses.send_email(
            Source=os.environ['SES_FROM_EMAIL'],
            Destination={'ToAddresses': [email]},
            Message={
                'Subject': {'Data': subject},
                'Body': {'Text': {'Data': body_text}}
            }
        )
        print(f"Successfully streamed welcome email payload to {email}")
    except Exception as e:
        print(f"SES Welcome Email Failed: {str(e)}")

def lambda_handler(event, context):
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
        if not event.get('body'):
            return {
                'statusCode': 400,
                'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
                'body': json.dumps({'error': 'Missing request body'})
            }
            
        body = json.loads(event['body'])
        email = body['email']
        name = body['name']
        department = body.get('department', 'General')
        role = body.get('role', 'Employee')
        manager = body.get('manager', 'Not Assigned')
        joining_date = body.get('joining_date', 'TBD')
        employment_type = body.get('employment_type', 'Full-Time')
        
        # CHANGED: Replaced the long uuid.uuid4() string generator with custom formatted ID method
        employee_id = generate_short_employee_id()
        
        # 1. Generate the temporary credential explicitly in code
        temp_password = generate_temp_password()
        
        # 2. Save canonical record to DynamoDB
        table = dynamodb.Table(os.environ['TABLE_NAME'])
        table.put_item(Item={
            'employee_id': employee_id,
            'name': name,
            'email': email,
            'department': department,
            'role': role,
            'manager': manager,
            'joining_date': joining_date,
            'employment_type': employment_type,
            'status': 'Onboarding Started',
            'created_at': datetime.now().strftime('%Y-%m-%d'),
            'workflow_status': {
                'document_collection': 'IN-PROGRESS',
                'it_provisioning': 'PENDING',
                'policy_signoff': 'PENDING',
                'manager_intro': 'PENDING'
            },
            'documents': {
                'id_proof': 'missing',
                'degree_certificate': 'missing',
                'offer_letter': 'missing'
            }
        })
        
        # 3. Provision user profile with the generated password, suppressing Cognito default mail
        cognito.admin_create_user(
            UserPoolId=os.environ['USER_POOL_ID'],
            Username=email,
            TemporaryPassword=temp_password, 
            UserAttributes=[
                {'Name': 'email', 'Value': email},
                {'Name': 'name', 'Value': name},
            ],
            MessageAction='SUPPRESS'
        )
        
        # 4. Dispatch the single unified credential email via SES
        send_welcome_email(name, email, employee_id, temp_password)
        
        # 5. Start Step Functions Workflow
        stepfunctions.start_execution(
            stateMachineArn=os.environ['STEP_FUNCTION_ARN'],
            input=json.dumps({"employee_id": employee_id, "email": email})
        )
        
        return {
            'statusCode': 201,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type,Authorization'
            },
            'body': json.dumps({
                'message': 'Employee profile initialized successfully.',
                'employee_id': employee_id,
                'email': email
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