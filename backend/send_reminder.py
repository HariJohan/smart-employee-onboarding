import json
import boto3
import os

ses = boto3.client('ses')

def lambda_handler(event, context):
    # Explicitly pull all pipeline parameters passed from Step Functions
    email = event.get('email')
    employee_id = event.get('employee_id')
    
    # Validation fallback check to prevent running with empty variables
    if not email or not employee_id:
        raise ValueError(f"Missing context parameters. Received: email={email}, employee_id={employee_id}")
        
    subject = "Action Required: Complete Your Onboarding Documentation ⚠️"
    
    # Customized text body to include the explicit registration code required by your new login screen
    body_text = f"""Hello,

This is a reminder that you have pending documentation required for your onboarding setup. 

Please log in to the portal using your credentials:
-------------------------------------------------------
Registered Email:  {email}
Employee ID (UUID): {employee_id}
-------------------------------------------------------

Please upload your missing ID Proof, Degree Certificate, or Signed Offer Letter as soon as possible.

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
        print(f"Reminder email successfully dispatched to {email}")
    except Exception as e:
        print(f"Reminder email transmission failed: {str(e)}")
        # FIXED: Raising the exception tells Step Functions that this execution block explicitly failed
        raise e
        
    # Return the clean, complete state dictionary back to the state machine loop
    return {
        "employee_id": employee_id,
        "email": email
    }