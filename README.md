# 🚀 Smart Employee Onboarding & Identity Service

A production-ready, cloud-native, serverless onboarding automation engine built entirely on AWS. This system eliminates manual corporate checklists by orchestrating automated workflows across disparate layers—handling ingestion, identity creation, credential delivery, continuous file verification loops, asset mapping, and security alerts.

---

# 🏗️ Core Architecture & System Flow

The application utilizes an asynchronous, event-driven, VPC-free architecture designed to scale seamlessly to zero cost when idle.

```text
[ NEW HIRE / HR ADMIN ] ──(HTTPS)──► [ Amazon S3 Web Endpoint ]
                                                 │
                                       (REST API Payload)
                                                 ▼
                                     [ Amazon API Gateway ]
                                                 │
                                   ┌─────────────┴─────────────┐
                                   ▼                           ▼
                       [ create_employee Lambda ]  [ upload_document Lambda ]
                                   │                           │
         ┌─────────────────────────┼─────────────────────────┐ │
         ▼                         ▼                         ▼ ▼
 [ Amazon DynamoDB ]      [ Amazon Cognito ]      [ AWS Step Functions ] ──► [ Amazon S3 ]
(Profile Records &     (Isolated User Registry   (State Machine Workflow   (Encrypted Documents
 Workflow Statuses)      & Temporary Password)     Orchestration Engine)         Bucket)
         │                         │                         │
         ▼                         ▼                         ▼
 [ Administrative ]       [ Amazon SES Welcome ]    [ Continuous Wait/Check Loop ]
[Overrides Dashboard]    (Secure Link & Credentials) (30s Polling / SES Reminders)
                                                             │
                                                             ▼
                                                    [ Linear Downstream ]
                                                    [ Provisioning Track ]
                                                             │
                                                             ▼
                                                    [ Amazon SNS Alerts ]
```

---

# 🔄 End-to-End Workflow Stages

## 1. Intake & Short ID Generation
The HR manager submits user data via `dashboard.html`.

The `create_employee` Lambda triggers and generates a memorable corporate identifier:

```text
EMP-YY-NNN
Example: EMP-26-042
```

## 2. Dynamic Provisioning
The backend:

- Creates a transactional record in DynamoDB
- Provisions a user in Amazon Cognito
- Generates a secure temporary password
- Suppresses Cognito's default system email

## 3. Unified Communications Handshake
Amazon SES sends a customized welcome email containing:

- Static S3 login portal URL
- Employee ID
- Temporary credentials

## 4. State Machine Orchestration
The Lambda starts an AWS Step Functions execution to track onboarding compliance.

## 5. Smart Validation Loop
Step Functions continuously checks whether required documents exist:

- `id_proof`
- `degree_certificate`
- `offer_letter`

If any are missing:

1. Enter a <Bold>30-second Wait State</Bold>
2. Trigger `send_reminder` Lambda
3. Send SES reminder email
4. Loop back for revalidation

## 6. Encrypted Gateway Uploads
Employees authenticate through `portal1.html`.

Documents are:

- Base64 encoded
- Processed through API Gateway
- Stored in Amazon S3
- Protected with <Bold>AES256 server-side encryption</Bold>

## 7. Downstream Provisioning & Alerts
After verification:

- IT Provisioning
- Policy Sign-off
- Manager Introduction

Finally, a consolidated onboarding summary is published via <Bold>Amazon SNS</Bold>.

---

# 📂 Repository Directory Layout

```text
smart-employee-onboarding/
│
├── frontend/                     # Static Client Web Interfaces
│   ├── dashboard.html            # Administrative Monitoring Dashboard
│   └── portal1.html              # Employee Login & Upload Portal
│
├── backend/                      # AWS Lambda Functions (Python)
│   ├── create_employee.py        # Employee creation & Cognito provisioning
│   ├── upload_document.py        # Document upload & S3 processing
│   └── send_reminder.py          # Reminder & workflow notification engine
│
├── infrastructure/               # Infrastructure-as-Code Artifacts
│   ├── step_functions_asl.json   # Step Functions state machine definition
│   └── iam_policies.json         # Least-privilege IAM policies
│
├── docs/                         # Architecture & Validation Assets
│   ├── architecture_diagram.png
│   ├── step_functions_green.png
│   └── er_diagram.png
│
├── .gitignore
└── README.md
```

---

# 💾 Core Data Model (Amazon DynamoDB)

The system uses a <Bold>single-table NoSQL design</Bold>.

## Primary Partition Key

```text
employee_id (String)
Pattern: EMP-YY-NNN
```

## Example Item Structure

```json
{
  "employee_id": "EMP-26-419",
  "name": "Nivas",
  "email": "nivas@example.com",
  "department": "DevOps",
  "role": "Cloud Engineer",
  "manager": "Alex Smith",
  "joining_date": "2026-08-01",
  "employment_type": "Full-Time",
  "status": "Documents Verified",
  "created_at": "2026-07-17",
  "workflow_status": {
    "document_collection": "COMPLETE",
    "it_provisioning": "PENDING",
    "policy_signoff": "PENDING",
    "manager_intro": "PENDING"
  },
  "documents": {
    "id_proof": "uploaded",
    "degree_certificate": "uploaded",
    "offer_letter": "uploaded"
  }
}
```

---

# ⚙️ Deployment & Configuration Guide

## 1. AWS Prerequisites

### Amazon SES
Verify:

- Sender email (`SES_FROM_EMAIL`)
- Any test recipient emails (while in Sandbox mode)

### Amazon Cognito
Create a User Pool with:

- Email attribute
- Name attribute

### Amazon DynamoDB
Create a table named:

```text
EmployeeOnboarding
```

Partition Key:

```text
employee_id (String)
```

---

## 2. Lambda Environment Variables

### `create_employee`

```env
TABLE_NAME=EmployeeOnboarding
USER_POOL_ID=your-user-pool-id
STEP_FUNCTION_ARN=your-step-function-arn
SES_FROM_EMAIL=verified-sender@example.com
PORTAL_URL=https://your-s3-website-url/portal1.html
```

### `upload_document`

```env
TABLE_NAME=EmployeeOnboarding
DOCUMENTS_BUCKET=your-document-bucket
SNS_TOPIC_ARN=your-sns-topic-arn
```

### `send_reminder`

```env
SES_FROM_EMAIL=verified-sender@example.com
```

---

# 🛠️ Operational Runbook

## Handling Workflow Failures

If a Step Functions execution fails:

1. Open the failed execution
2. Select the red error node
3. Open the linked CloudWatch Logs
4. Inspect the exception

### Common Issues

#### `KeyError`
One or more required environment variables are missing.

#### SES Sending Failure
The recipient email is not verified while SES is still in Sandbox mode.

### Recovery

After fixing the issue:

1. Return to AWS Step Functions
2. Choose <Bold>New Execution</Bold>
3. Restart the onboarding workflow

---

# 🛡️ Security & Compliance

## Least-Privilege IAM
Each Lambda has only the permissions required for:

- Specific DynamoDB actions
- Designated S3 paths
- Required SNS/SES operations

## Encryption at Rest
All uploaded documents are stored with:

```text
AES256 Server-Side Encryption
```

## Client-Side Identity Validation
`portal1.html` performs:

- Employee ID validation
- Credential alignment checks
- Upload authorization checks

before any document interaction is permitted.

---

# 🚀 Key AWS Services Used

<Grid columns={{
