import base64
import json
import os

import boto3

# AWS Clients
dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")
s3 = boto3.client("s3")

# Environment Variables
TABLE_NAME = os.environ.get("TABLE_NAME", "EmployeeOnboarding")
BUCKET_NAME = os.environ.get("DOCUMENTS_BUCKET")
SNS_TOPIC_ARN = os.environ.get("SNS_TOPIC_ARN")

# Validation Rules
ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"]
MAX_FILE_SIZE_MB = 5

# Required onboarding documents
REQUIRED_DOCUMENTS = [
    "id_proof",
    "degree_certificate",
    "offer_letter"
]

# CORS Headers
CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type,Authorization",
}


def response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body)
    }


def lambda_handler(event, context):
    try:
        # Handle preflight request
        if event.get("httpMethod") == "OPTIONS":
            return response(200, {"message": "OK"})

        # Parse request body
        body = event.get("body", {})
        if isinstance(body, str):
            body = json.loads(body)

        employee_id = body.get("employee_id")
        file_name = body.get("file_name")
        file_type = body.get("file_type")
        file_content_base64 = body.get("file_content")
        doc_category = body.get("doc_category")

        # Validate required fields
        if not all([employee_id, file_name, file_type, file_content_base64, doc_category]):
            return response(400, {"error": "Missing required upload parameters"})

        # Validate file type
        if file_type not in ALLOWED_TYPES:
            return response(400, {
                "error": f"Invalid file type. Allowed: {ALLOWED_TYPES}"
            })

        # Decode file
        file_binary = base64.b64decode(file_content_base64)

        # Validate file size
        file_size_mb = len(file_binary) / (1024 * 1024)
        if file_size_mb > MAX_FILE_SIZE_MB:
            return response(400, {
                "error": f"File exceeds {MAX_FILE_SIZE_MB}MB limit"
            })

        # Upload to S3
        s3_key = f"documents/{employee_id}/{doc_category}_{file_name}"

        s3.put_object(
            Bucket=BUCKET_NAME,
            Key=s3_key,
            Body=file_binary,
            ContentType=file_type,
            ServerSideEncryption="AES256"
        )

        # Update DynamoDB
        table = dynamodb.Table(TABLE_NAME)

        # Get existing employee item
        existing = table.get_item(Key={"employee_id": employee_id})
        item = existing.get("Item", {})

        # Extract employee profile data details dynamically for notifications fallback
        employee_name = item.get("name", "N/A")
        employee_email = item.get("email", "N/A")

        # Existing documents map
        documents = item.get("documents", {})

        # Update uploaded document status
        documents[doc_category] = "uploaded"

        # Save entire map back (avoids overlapping path error)
        table.update_item(
            Key={"employee_id": employee_id},
            UpdateExpression="SET #docs = :docs",
            ExpressionAttributeNames={
                "#docs": "documents"
            },
            ExpressionAttributeValues={
                ":docs": documents
            },
            ReturnValues="UPDATED_NEW"
        )

        # Check if all required documents are uploaded
        all_uploaded = all(
            documents.get(doc) == "uploaded"
            for doc in REQUIRED_DOCUMENTS
        )

        # Update onboarding status if complete
        if all_uploaded:
            workflow_status = item.get("workflow_status", {})
            workflow_status["document_collection"] = "COMPLETE"

            table.update_item(
                Key={"employee_id": employee_id},
                UpdateExpression="SET #status = :status, #workflow = :workflow",
                ExpressionAttributeNames={
                    "#status": "status",
                    "#workflow": "workflow_status"
                },
                ExpressionAttributeValues={
                    ":status": "Documents Verified",
                    ":workflow": workflow_status
                }
            )

            # Send SNS notification containing complete structured profile details
            if SNS_TOPIC_ARN:
                message_body = (
                    f"Hello HR Operations,\n\n"
                    f"All required onboarding documentation has been collected successfully.\n\n"
                    f"Employee Profile Summary:\n"
                    f"---------------------------------------------------\n"
                    f"Employee ID : {employee_id}\n"
                    f"Full Name   : {employee_name}\n"
                    f"Email Address: {employee_email}\n"
                    f"---------------------------------------------------\n\n"
                    f"The onboarding state machine tracking will now advance to the next step."
                )

                sns.publish(
                    TopicArn=SNS_TOPIC_ARN,
                    Subject=f"Documents Received - {employee_name} ({employee_id})",
                    Message=message_body
                )

        return response(200, {
            "message": f"Document {doc_category} uploaded successfully",
            "s3_key": s3_key,
            "all_documents_complete": all_uploaded,
            "documents": documents
        })

    except Exception as e:
        print("ERROR:", str(e))
        return response(500, {
            "error": str(e)
        })