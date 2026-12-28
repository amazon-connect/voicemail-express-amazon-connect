# Troubleshooting Voicemail Express
Below are some common problems customers have encountered with the appropriate resolution.

## General troubleshooting tips
-  If you are experiencing issues, set the logging level of the Lambda functions to DEBUG. You can change this setting by going to the 4 core functions (VMXRecordingProcessor, VMXTranscriber, VMXPackager, VMXPresigner) and changing the application logging level to `DEBUG`. This will provide the most detail. Refer to the [Configuring advanced logging controls for Lambda functions](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-cloudwatchlogs-advanced.html) section of the AWS Lambda guide for more details.
-  The flow of events, at a high level, is:
    -  CTR is emitted
    -  VMXRecordingProcessor function
    -  VMXTranscriber function
    -  VMXPackager function
    -  VMXPresigner function (VMXPackager calls this function)
-  Begin troubleshooting at the VMXRecordingProcessor function. Check the CloudWatch logs to see if the function succeeded and that the file was created and placed in S3
-  Once you validate that the file was created, look to see if there were any errors in the VMXTranscriber function. Depending on how closely you are monitoring progression, you can also look in the Transcribe console to see if the Transcription process is still running, completed, or returned an error.

## General Issues
### I am not getting any voicemails
Make sure that you are setting the **vmx3_flag** value to `1` in your contact flows. This must be set in order for the VMXKVStoS3 function to know that it should process this record as a voicemail.

## Email Delivery Issues
### I see no errors, but email is not being delivered
1.  Validate that the email addresses or domain have been validated in SES
2.  For agent voicemails, validate that the agent ID is their email address
3.  For queue voicemails, validate that you have added the **vmx3_queue_email** tag to the queue and populated it with a valid email address.
4.  If you are using a custom template, make sure all variables referenced in the template exist as contact attributes on the call
5.  If the VMXPackager logs show an access denied error for `ses:SendEmail`, check that the packager role's policy (**VMX_Packager_Policy_&lt;instance alias&gt;**) allows `ses:SendEmail` on both the identity and template resources in the region (`arn:aws:ses:REGION:ACCOUNT:identity/*` and `arn:aws:ses:REGION:ACCOUNT:template/*`; `aws-us-gov` in GovCloud)

## Removal Issues
### The VMXContactFlowStack fails to delete, causing the parent stack to fail as well.
Make sure that you remove the test flow from any phone numbers in your Amazon Connect Customer Basic instance. If it is associated to a phone number, the delete will fail. Once you make that change, re-try the delete and it should now succeed.

### The VMXCoreStack fails to delete, causing the parent stack to fail as well.
If there are any files in the S3 buckets created by the stack, the delete will fail intentionally. You must decide what to do with your files. You can opt to delete them, move them, or re-run the delete, choosing the option to keep the bucket resources. If you delete them or move them, re-run the delete and it should succeed.

## Upgrade Issues
### The upgrade succeeded but the voicemails are not being delivered. VMXRecordingProcessor function fails at step 1.
When upgrading from previous versions, make sure to complete the CloudFormation template parameters. In older versions, access to the Amazon Connect Customer Basic recording store was not necessary. That was added in 2025.09.12. If you did not include the recording bucket ARN in the template, the solution will fail. Re-run the update, making sure to complete the parameters.