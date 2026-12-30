# Voicemail Express V3

> [!IMPORTANT]
> As of the 2026.12.30 release of this solution, Amazon Connect Customer includes a ![built-in voicemail capability](https://docs.aws.amazon.com/connect/latest/adminguide/connect-voicemail.html). All organizations on Connect with a need for voicemail should migrate to that capability instead of using Voicemail Express. 

> [!IMPORTANT]
>From this release (2026.12.30) onwards, no new capabilities will be added to Voicemail Express. 

Voicemail Express is designed to provide basic voicemail functionality to Amazon Connect Customer Basic. It has been designed to work seamlessly behind the scenes, providing voicemail options for all agents and queues by default. It is an evolution of the Voicemail Express solution that was created specifically for Service Cloud Voice customers by the AWS team that worked with Salesforce to develop Service Cloud Voice. That solution has been cloned and included with Service Cloud Voice, and is now used at scale by customers on that offering. This version removes the Salesforce-centric options, providing the same easy-to-deploy-and-use voicemail option for standard Amazon Connect Customer Basic customers. Typically speaking, Voicemail Express can be deployed and validated in less than 15 minutes. 

![Voicemail Express Architecture](Docs/Img/vmx3_20250912.png)

## What's new in VMX3 (2026.12)
### New Features
**Deliver Voicemail as Email Attachments**

Enables the option to attach the voicemail recording to emails as a .wav file, in addition to the presigned URL link provided by the email template. Attachments are enabled in two steps: set **Enable Voicemail Recording as an Attachment with Email?** to `yes` on the stack, then set the `vmx3_email_attach_voicemail` contact attribute to `true` on the contacts that should receive attachments. See [email delivery](Docs/vmx_email.md) for details.

-  **Documentation Updates**: 
   -  Documentation updates to reflect current branding
-  **Fixes/Improvements:**
   -  Fixed an issue that prevented email address overrides
   -  Fixed the formatting of the guided view to prevent rendering issues with the player
   -  Fixed the GovCloud email permissions to use the GovCloud partition
   -  Updated the email permissions for the current Amazon SES model: `ses:SendEmail` and `ses:SendTemplatedEmail` are now granted on identities and templates, and the unused `SendRawEmail` permission was removed
   -  Increased the Packager function memory to 512 MB to support email attachments
   -  Added the `vmx3` workload type (`connect:WorkloadType`) to your Amazon Connect Customer Basic instance when task or guided task delivery is enabled. The value is not removed if Voicemail Express is uninstalled.
   -  Updated the SES template tool function to Python 3.13
   -  Updated GovCloud templates to use Anthropic 5.5 models.

## How it works
With Voicemail Express, customers can have the option to leave a voicemail for an individual agent or an Amazon Connect Customer Basic Queue. Once the voicemail is recorded, a series of processes take place in the following order:
1. Voicemail recording is extracted and stored in S3 as a .wav file
1. The recording is transcribed using Amazon Transcribe
1. (If necessary) A presigned URL is generated that provides access to the voicemail recording without the need for further authentication
1. The voicemail is packaged for delivery, including the transcription, optional generative AI summary, presigned URL, and contact data. It is then delivered as an Amazon Connect Customer Basic Task, Guided Task, or via email using Amazon Simple Email Service (SES), depending on your configuration.

Voicemail presigned URLs are configured for a maximum length of 7 days. After 7 days, the presigned URL is no longer valid. A separate timeframe is configured for the recordings, which are lifecycled as desired once that timeframe is met. During deployment, you have the option to configure the lifecycle window, if desired. Additionally, you have the option to keep, archive, or delete voicemail recordings. 

## Deployment and Management
### How to deploy
To deploy Voicemail Express, you will need to complete the following:
1. Complete the [Voicemail Express Prerequisites](Docs/vmx_prerequistes.md)
1. Complete the [Voicemail Express Installation](Docs/vmx_installation_instructions.md) (all regions EXCEPT GovCloud)
1. Complete the [Voicemail Express Installation](Docs/vmx_govcloud_deployments.md) (For GovCloud)

### How to upgrade
To upgrade Voicemail Express, follow the [Upgrade Your Installation](Docs/vmx_upgrade.md) instructions.

### How to uninstall
To remove Voicemail Express follow the instructions below:
1.  [Removing/Uninstalling Voicemail Express](Docs/vmx_uninstall.md)

## Using Voicemail Express
Once Voicemail Express has been deployed, you can learn more about the core functions and additional options by reading the documentation below.

### Core Capabilities
-  [High-level overview of the Voicemail Express solution](Docs/vmx_core.md)
-  [More about the Amazon Connect Customer Basic Guided Tasks delivery mode](Docs/vmx_guided_tasks.md)
-  [More about the Amazon Connect Customer Basic Tasks delivery mode](Docs/vmx_tasks.md)
-  [More about the email delivery mode](Docs/vmx_email.md)

### Additional Options
-  [Allow agents to self-service voicemails](Docs/vmx_selfserve.md)
-  [Present voicemail options to customers in queue](Docs/vmx_inqvm.md)
-  [Give customers more time to leave voicemail messages](Docs/vmx_longer_messages.md)
-  [Configure customer-managed KMS keys for buckets and streams](Docs/vmx_cmkms.md)

## Troubleshooting, Support, and Changelog
-  [Troubleshooting Common Voicemail Issues](Docs/vmx_troubleshooting.md)
-  [Testing Voicemail Express](Docs/vmx_testing.md)
-  [How to get support](Docs/vmx_support.md)
-  [View the change log](Docs/vmx_changelog.md)

## Roadmap
The following items are currently planned for future releases. Changes to roadmap depend on feedback, however one overarching tenet of Voicemail Express is to keep the solution lightweight, with a minimal number of required services and administration, and to replace functionality with native Amazon Connect Customer Basic features as soon as they become available. 

-  Reduce dependence on services external to Amazon Connect Customer Basic
-  Move to Contact Lens-generated transcriptions once available with IVR recordings
-  Include recordings as attachments to Tasks once available, removing the need for presigned URLs on task-based voicemails

## Current Published Version
### 2026.12.30
This is the published version of the code and templates that has been deployed to our S3 buckets and will be used during a normal deployment.

## Acknowledgements
While the code and documentation have been predominantly pushed by [Jason Douglas](https://github.com/dougjaso), this is largely due to internal team processes. This version of Voicemail Express 3 has been built and tested by a number of people including:

-  [Jason Douglas](https://github.com/dougjaso): Base solution design, roadmap, feature management, brute force Python developer, nitpicker.
-  [Steve Earl](https://github.com/SteveEarl-AWS): (Converted) Python code developer, (Formerly) NodeJS code developer, KVS processing magician, remodeler of cabins.
-  [Rob Pittfield](https://github.com/robpittfield2): Load testing mastermind, community relations, professional-grade sanity checker, herder of cats.