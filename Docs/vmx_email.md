# Delivering Voicemails as Email via Amazon Simple Email Service (SES)
Email delivery is fairly straightforward from an AWS perspective. Once you have [validated the email domain/addresses](vmx_prerequistes.md#setup-steps-for-email-delivery), and configured queue emails appropriately, there is little else to manage. The main effort here would be on creating additional email templates, where required.

## Routing Emails to Agent Email Addresses
Agent email address field is selectable on deployment and can be either: `Email, SecondaryEmail, or Username`. For SAML implementations, you will be using either `SecondaryEmail` or `Username`. Other implementations may use whichever field is appropriate. The agent's email address must be in one of these fields. 

## Additional Contact Attributes Specific to Email
There are four additional contact attributes that apply to this delivery model:
-  **vmx3_email_from (Optional)**: (email address) email address to send the voicemail FROM. If this is not provided, the default FROM address configured during implementation will be used.
    -  Example: 'email_from':'my_company@example.com'
-  **vmx3_email_to (Optional)**: (email address) email address to send the voicemail TO. If this is not provided, and it cannot be determined by looking at the agent or queue data, the default TO address configured during implementation will be used.
    -  Example: 'email_to':'my_company@example.com'
-  **vmx3_email_template (Optional)**: (template name) Amazon SES email template to use when sending this email.  If this is not provided, the default email template configured during implementation will be used.
-  **vmx3_email_attach_voicemail (Optional)**: (true/false) voicemail recording will be attached to the email as a .wav file, in addition to the presigned URL provided by the email template. This allows agents to continue to access or download the voicemail after the presigned URL expires. Attachments require two steps:
    1.  Set **Enable Voicemail Recording as an Attachment with Email?** to `yes` when deploying or updating the stack.
    1.  Set this attribute to `true` (lowercase) on the contact. If the attribute is missing or has any other value, the recording is not attached.
    -  Recordings larger than 28 MB are sent without the attachment to stay within the Amazon SES message size limit.
    -  Example: 'vmx3_email_attach_voicemail':'true'
> [!Important] 
> This option removes the security features of using presigned URLs. Users will be able to download, forward, save, etc the voicemail files sent to them. 

## Creating New Email Templates Using the Provided Lambda Functions
To help customers manage email templates, the Voicemail Express solution includes an AWS Lambda function that allows for easy creation, modification, and deletion of email templates. You do not have to use this function to build or modify templates, however SES only provides programmatic or CLI methods for managing templates; there is no GUI.

### Standard Data Included with the Email Request
The standard configuration passes along a few key data elements by default. These are values that may not be a part of the contact trace record and have been set by the VMXPackager Lambda function. These data elements can be referenced in any custom templates that you use without additional configuration.

-  **vmx3_from**: the phone number that the customer called from or provided as a callback number
-  **vmx3_agent_name**: the name of the agent that this voicemail was intended for (for emails routed to a specific agent)
-  **vmx3_presigned_url**: the presigned URL of the voicemail recording
-  **vmx3_transcript_contents**: the transcript of the voicemail

In SES templates, you reference these variables using double curly braces. For example, in your template code, you would reference entity_name as follows: `This is a voicemail for {{entity_name}}.`

### Using Custom Data in Templates
Since all contact attributes are passed along as data with the email request, you can use any contact attribute value in your templates. Your custom attributes are referenced in the same manner as the standard attributes, with double curly braces. For example, if you had an attribute named `customer_level` you could reference that as follows: `Voicemail from a {{customer_level}} customer.`

### Using the VMXSESTool function
The VMXSESTool Lambda function is designed to give users an easy way to create and manage templates without having to write new code. To invoke the function, you create test events. The test events will tell the function which method to execute and pass along the required data. Each supported method is detailed below. The test events require different values to work correctly. They are defined below:
-  **mode**: (create|get|update|delete) This defines the operation to perform; **create** a new template, **get** an existing template, **update** an existing template, **delete** an existing template
-  **template_name**: (string) The name of the template
-  **template_subject**: (string) The email subject. This can include attribute keys (in double curly braces)
-  **template_text**: (string) The plain text formatted version of the email. This is used when viewing the email in a plain text email application. This can include attribute keys (in double curly braces).
-  **template_html**: (string) The HTML formatted version of the email. This is used when viewing the email in a client that supports HTML email.

#### Example Test Events
Create a new template:
```
{
  "mode":"create",
  "template_name":"NewAgent",
  "template_subject":"New Amazon Connect Voicemail",
  "template_text":"Dear {{vmx3_agent_name}}, A voicemail was left for you from {{vmx3_from}}. You can listen to the message via the following URL: {{vmx3_presigned_url}}.",
  "template_html":"<div style="width: 100%; height: 80px; background-color: #415266; display: flex; align-items: center; padding-left: 5px; clear: both;font-family: sans-serif"><img src="https://raw.githubusercontent.com/amazon-connect/voicemail-express-amazon-connect/refs/heads/main/Docs/Img/connect.png" alt="Logo" style="max-height: 70px; width: auto;" /><h3 style="color: white; margin-left: 10px; font-size: 24px; font-family: sans-serif"> Amazon Connect Voicemail </h3></div><p style="font-family: sans-serif">You have a new voicemail from {{vmx3_from}}.</p><p style="font-family: sans-serif"><a href="{{vmx3_presigned_url}}">Listen to the voicemail.</a></p><h3 style="font-family: sans-serif">Generative AI Summary:</h3><p style="font-family: sans-serif">{{vmx3_genai_summary}}</p><h3 style="font-family: sans-serif">Voicemail Transcript:</h3><p style="font-family: sans-serif">{{vmx3_transcript_contents}}</p>"
}
```
Get an existing template:
```
{
  "mode":"get",
  "template_name":"NewAgent"
}
```

Update an existing template:
```
{
  "mode":"update",
  "template_name":"NewAgent",
  "template_subject":"New Amazon Connect Voicemail",
  "template_text":"Dear {{vmx3_agent_name}}, A voicemail was left for you from {{vmx3_from}}. You can listen to the message via the following URL: {{vmx3_presigned_url}}",
  "template_html":"<div style="width: 100%; height: 80px; background-color: #415266; display: flex; align-items: center; padding-left: 5px; clear: both;font-family: sans-serif"><img src="https://raw.githubusercontent.com/amazon-connect/voicemail-express-amazon-connect/refs/heads/main/Docs/Img/connect.png" alt="Logo" style="max-height: 70px; width: auto;" /><h3 style="color: white; margin-left: 10px; font-size: 24px; font-family: sans-serif"> Amazon Connect Voicemail </h3></div><p style="font-family: sans-serif">You have a new voicemail from {{vmx3_from}}.</p><p style="font-family: sans-serif"><a href="{{vmx3_presigned_url}}">Listen to the voicemail.</a></p><h3 style="font-family: sans-serif">Generative AI Summary:</h3><p style="font-family: sans-serif">{{vmx3_genai_summary}}</p><h3 style="font-family: sans-serif">Voicemail Transcript:</h3><p style="font-family: sans-serif">{{vmx3_transcript_contents}}</p>"
}
```

Delete an existing template:
```
{
  "mode":"delete",
  "template_name":"NewAgent"
}
```
