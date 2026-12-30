# Voicemail Express 3 Changelog
## 2026.12.30
-  Fixed an issue where the Packager could not send email because its role was missing the `ses:SendTemplatedEmail` permission. The permission is now granted on email identities and email templates, alongside `ses:SendEmail`, because the SES v2 `SendEmail` operation with a template requires both. (identified and confirmed by [xsteinma](https://www.linkedin.com/in/michael-steinmetz-9950321/))
-  Added a Guided Task prerequisite: users who receive voicemails as Guided Tasks need **Agent Applications > Custom views** access in their security profile
-  Updated the Bedrock prerequisite to list Claude Sonnet 5.5 as the GovCloud model
## 2026.12.25
-  Fixed an issue that prevented email address overrides
-  Fixed an issue where an empty vmx3_email_from or vmx3_email_to attribute caused email delivery to fail
-  Fixed the formatting of the guided view to prevent rendering issues with the player
-  Fixed the GovCloud SES permissions, which used the commercial partition ARN
-  Updated the Packager SES permissions to match the current Amazon SES model. The `ses:SendEmail` permission is now granted on both email identities and email templates. The `ses:SendTemplatedEmail` and `ses:SendRawEmail` permissions were removed because Voicemail Express sends all email through the SES v2 `SendEmail` operation with a template.
-  Set the attachment content transfer encoding explicitly (Base64) for email attachments
-  Added option for the voicemail recording to be attached to emails as a .wav file (based on work by [sarbijit](https://github.com/kgopelom))
    -  New stack parameter: Enable Voicemail Recording as an Attachment with Email? (default: no)
    -  Recordings are attached only when the stack parameter is set to yes AND the contact has vmx3_email_attach_voicemail set to true
    -  All emails continue to use SES templates, so custom templates and the vmx3_email_template attribute work with attachments
    -  Recordings larger than 28 MB are sent without the attachment
-  Added the `vmx3` value to the `connect:WorkloadType` predefined attribute when task or guided task delivery is enabled
    -  Existing workload types are preserved
    -  The value is left in place if the stack is deleted, since contacts may be sorted or queried by it
    -  New Lambda function: VMX3-WorkloadType (a CloudFormation custom resource)
    -  The example task flow (VMX3_Basic_Task_Flow) and the default guided task flow (VMX3_Guided_Task_Flow) now have a **Set WorkloadType** block that sets `connect:WorkloadType` to `vmx3`
-  Increased the Packager function memory from 128 MB to 512 MB
-  Updated the SES template tool function from Python 3.12 to Python 3.13
-  Updated the GovCloud generative AI summary model from Claude 3.5 Sonnet to Claude Sonnet 5.5 (`us-gov.anthropic.claude-sonnet-5-5`)
    -  Claude models no longer receive the `temperature` and `topP` settings, because Claude Sonnet 5.5 rejects non-default sampling parameters. Amazon Nova Lite settings are unchanged.
-  Updated views with new branding
-  General document edits and fixes
## 2025.09.13
-  Fixed an issue with the sub_build_data_payload code that prevented agent emails from being correctly set
-  Fixed an issue with the sub_ses_email code that prevented queue emails from being set correctly
-  Fixed an issue with the default agent email template that was causing agent-specific emails to fail
-  Updated email documentation with correct example code for templates
-  Added GovCloud version to repo
## 2025.09.12
-  Changed VMX3 process to use Amazon Connect's IVR recording feature instead of KVS. Including ability to specifically extract VM from full IVR Recording use cases.
-  Added Generative AI summary option
-  Switched from agent personal queues to preferred agent routing for better control over tasks when agents are unavailable
-  Added in queue voicemail option and examples
-  Configuration now supports GovCloud
-  Added support for bucket versioning
-  Validated and documented operation with customer-managed KMS keys (based on work by [Kgopelo](https://github.com/kgopelom))
-  Validated voicemails up to 25 minutes long
-  Performance tested up to 2000 voicemails per hour
-  Added documentation for supporting long voicemails
-  Added documentation for supporting self-service voicemails
-  Truncated voicemail transcripts to meet task reference limits
-  Additional voicemail filtering to support high volume environments
-  Updated recording and transcript bucket folder structure to make files easier to find
-  Updated all functions to Python 3.13
-  Updated logging configuration on all functions
-  Updated HTML code for email delivery
-  Updated Agent View when using guided tasks option
-  Added tagging to all resources
-  Added tagging to contacts
-  Fixed the MIME type to improve browser playback compatibility

## 2024.09.01
-  Added guided task option, visualizing a player, and obfuscating short lived URL
-  IAM Roles and policies by function instead of one central role/policy
-  Updated Email process to allow users to select the User field which contains the agent email
-  Fixed an issue with email templates that prevented dynamic template selection

## 2024.08.01
-  Rewrote KVStoS3 function in Python, completing conversion of code to Python 3.12
-  Switched to the GetMediaForFragmentList API for Kinesis Video Streams Archived Media to extract the audio from KVS.
-  Adopted native Lambda logging in all functions and improved logging
-  Improved error handling in all functions
-  Removed the Node common layer
-  Load-tested 1,000s of voicemails
-  Improved [Troubleshooting](Docs/vmx_troubleshooting.md) section
-  Added [Getting Support](Docs/vmx_support.md)
-  Added [Changelog](Docs/vmx_changelog.md)

## 2024.07.03
-  Updated KVS to S3 function to reduce error conditions in environments with heavy KVS use or long retention windows.
-  Updated all Lambda functions to use the native Lambda logging configuration
-  Changed code/template buckets to further separate from VMX2

## 2024.07.02
-  Improved CR filtering to reduce non-vmx records
-  Changed trigger configuration to reduce errors blocking subsequent records

## 2024.07.01
-  Added support for voicemail delivery via Amazon Simple Email Service

## 2024.06.01
-  Improved performance of the KVStoS3 function
-  Kinesis Data Stream filtering for records to reduce Lambda invocations
-  Added Voicemail date/time info to the task (based on work by [DanBloy](https://github.com/DanBloy))
-  Updated flow naming for consistency
-  Additional load testing

## 2024.05.01
-  Resolved an edge case that could allow a voicemail task to be duplicated
-  Resolved an issue where corrupted or invalid audio files would cause the transcription to fail, resulting in a lost voicemail
-  Added new messaging to identify KVS startup issues on first run, and to hopefully resolve them
-  Upgraded all Python functions to 3.12
-  Reduced the layer size for the Python layer

## 2024.03.20
-  Simplified deployment process.
-  Removed Salesforce-centric deployment options.
-  All voicemails are delivered as Amazon Connect tasks. The option to add other deliver modes will come in a future release. 
-  An Amazon Connect flow module named **VMX3VoicemailCoreModule** is provided. This provides a standard voicemail experience, sets all required attributes, and records the voicemail. You can use this module in any standard Amazon Connect inbound contact flow to provide the voicemail experience without needing to create a custom flow.
-  The VMX3TestFlow has been modified to use the **VMX3VoicemailCoreModule**.
-  Modified transcribe job name to eliminate conflicts.