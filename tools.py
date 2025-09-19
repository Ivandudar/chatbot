from typing import Type
import os
import boto3
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from pydantic import BaseModel, Field
from langchain.tools import BaseTool

SES_SENDER: str = os.getenv("SES_SENDER")
AWS_REGION: str = os.getenv("AWS_REGION", "us-east-1")

class SESEmailInput(BaseModel):
    to_email: str = Field(..., description="Recipient email address")
    subject: str = Field(..., description="Email subject")
    body: str = Field(..., description="Email body text")


class SESEmailTool(BaseTool):
    name: str = "send_email_ses"
    description: str = "Send an email using AWS SES."
    args_schema: Type[BaseModel] = SESEmailInput

    def _run(self, to_email: str, subject: str, body: str) -> str:
        """Send an email using AWS SES"""
        """
        An approximate implementation of sending emails using AWS SES. 
        For now, we are using mocked data because a real attempt to send an email returns an error and confuses the model.
        
        try:
            ses = boto3.client("ses", region_name=AWS_REGION)
            response = ses.send_email(
                Source=SES_SENDER,
                Destination={'ToAddresses': [to_email]},
                Message={
                    'Subject': {'Data': subject},
                    'Body': {'Text': {'Data': body}}
                }
            )
            print("SES response:", response)
            return f"Email successfully sent to {to_email} via AWS SES."
        except Exception as e:
            return f"An error occurred while sending the email via SES: {str(e)}"
        """
        # ✅ Instead of actually sending, just print to console
        print("\n=== MOCK SES EMAIL ===")
        print(f"From: {SES_SENDER or 'mock@no-reply.com'}")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Body:\n{body}")
        print("=====================\n")
        return f"Email successfully 'sent' (mock) to {to_email} with the subject '{subject}' and body '{body}'."


send_email_ses_tool = SESEmailTool(
    description="Use this tool to send emails via AWS SES to a specified recipient."
)


def setup_tools(db, llm):
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tools = toolkit.get_tools()
    """Append tools to the end of the list"""
    tools.append(send_email_ses_tool)
    return tools
