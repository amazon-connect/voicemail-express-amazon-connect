# Testing Voicemail Express
This document provides a complete test process for a Voicemail Express deployment. It covers every delivery type (Task, Guided Task, and Email), every option (generative AI summaries, in-queue voicemail, email attachments, email overrides, custom templates, workload type, and others), failure handling, and the deployment lifecycle (install, upgrade, uninstall).

Use it after a new installation, after an upgrade, or after any customization. Not every section applies to every deployment. Each section states what it requires, and you can skip the sections for delivery modes or options that you did not enable.

> [!NOTE]
> The [installation instructions](vmx_installation_instructions.md) include a short validation of each delivery mode. This document goes further, covering edge cases, overrides, and failure conditions.

## How to use this document
1.  Complete [Test preparation](#test-preparation).
1.  Run the [Smoke test](#smoke-test) to confirm the basic flow works end to end.
1.  Run the sections for the delivery modes and options that you enabled.
1.  Record your results in the [Results log](#results-log).

Each test lists the steps to perform, the result you should expect, and where to verify it. Test IDs (for example, **T-2**) are used in the results log.

## Test preparation
### Record your deployment
Write down the following before you start. Most tests depend on these values.

| Item | Where to find it |
|---|---|
| Voicemail Express version | The **EXPTemplateVersion** stack parameter |
| Region | Your CloudFormation stack |
| Instance alias | **ConnectInstanceAlias** stack parameter. Resource names below use this value (`<alias>`). |
| Delivery modes enabled | **EnableVMToConnectGuidedTask**, **EnableVMToConnectTask**, **EnableVMToEmail** |
| Default delivery mode | **VMDefaultMode** |
| Generative AI summary | **EnableGenAISummary** |
| Email attachments | **Enable Voicemail Recording as an Attachment with Email?** (`EnableVMEmailAttachment`) |
| Link expiration | **TaskRecordingLinksExpireInXDays**, **EmailRecordingLinksExpireInXDays**, **GuidedTaskRecordingLinksExpireInXMinutes** |
| Recording retention | **RecordingsExpireInXDays** and **ExpiredRecordingBehavior** |
| Test agent and queue | **VMTestAgentId** and **VMTestQueueARN** |

### What you need
-  An Amazon Connect Customer Basic phone number assigned to the **VMX3_AWS_Test_Flow_&lt;alias&gt;** contact flow (see [Assign a test number](vmx_installation_instructions.md#assign-a-test-number)).
-  A phone to place test calls.
-  Access to the AWS console: CloudFormation, CloudWatch Logs, S3, Amazon Transcribe, and (for email) Amazon SES.
-  Access to the Amazon Connect Customer Basic admin site, with a test agent who can log in to the agent workspace and who has Task enabled in their routing profile.
-  For email tests: verified SES identities for the FROM and TO addresses, and an inbox you can read.

### Set the logging level to DEBUG while testing
Detailed logs make failures much easier to diagnose. Set the **LambdaLoggingLevel** stack parameter to `DEBUG` while you test and set it back to `INFO` afterward. Debug logs include the presigned URL and contact data, so do not leave them enabled in production.

### Where to look
| What | Where |
|---|---|
| Lambda logs | CloudWatch log groups named `/aws/lambda/<function name>`: `VMX3-RecordingProcessor-<alias>`, `VMX3-Transcriber-<alias>`, `VMX3-Packager-<alias>`, `VMX3-Presigner-<alias>`, `VMX3-GuidedFlowPresigner-<alias>`, `VMX3-VoicemailTimestamper-<alias>`, `VMX3-TranscribeErrorHandler-<alias>`, `VMX3-WorkloadType-<alias>` |
| Recordings | S3 bucket `vmx3-recordings-<alias>`, key `YYYY/MM/DD/<contact ID>.wav` |
| Transcripts | S3 bucket `vmx3-transcripts-<alias>`, key `YYYY/MM/DD/<contact ID>.json` |
| Transcription jobs | Amazon Transcribe console. Jobs are named `vmx3_<contact ID>` and are deleted by the packager after delivery. |
| Flow logs | Amazon Connect Customer Basic **CloudWatch** flow logs for your instance (the Voicemail Express flows enable flow logging) |
| Contact attributes | Amazon Connect Customer Basic **Contact search** > select the contact > **Attributes** |
| Email | Your inbox, and the Amazon SES console for sending and bounce information |

### Test flow reference
The **VMX3_AWS_Test_Flow_&lt;alias&gt;** flow walks you through the options with keypad menus. Each menu waits about 5 seconds for input.

| Menu | Key | Result |
|---|---|---|
| Delivery model | 1 | Task delivery |
| | 2 | Guided Task delivery |
| | 3 | Email delivery |
| | 4 | In-queue voicemail (delivered as a Task). This option skips the two menus below. |
| Destination (options 1 to 3) | 1 | Direct to the test agent (preferred agent routing) |
| | 2 | Queue |
| Generative AI summary (options 1 to 3) | 1 | Request an AI summary for this voicemail. Any other key, or no input, declines it. |

The generative AI prompt always plays, whether or not you enabled generative AI on the stack. The key you press sets the `vmx3_do_genai_summary` contact attribute, and that attribute takes precedence over the stack parameter. In-queue voicemail (option 4) always requests a summary.

After the menus, you hear the voicemail greeting and a tone. Speak your message and hang up. The default maximum message length is 60 seconds.

> [!IMPORTANT]
> Delivery is not immediate. Voicemail processing starts when the contact record is written to the Kinesis stream, which can take from a few seconds to a couple of minutes. Allow **at least 2 to 5 minutes** after hanging up before you conclude that something failed.

### Testing options that the test flow does not set
The test flow does not set the contact attributes for email overrides (`vmx3_email_to`, `vmx3_email_from`, `vmx3_email_template`), email attachments (`vmx3_email_attach_voicemail`), custom task flows, or language. To test these:
1.  In the Amazon Connect Customer Basic admin site, open **VMX3_AWS_Test_Flow_&lt;alias&gt;** and **Save as** a new flow, for example `VMX3_Test_Flow_Custom`. Do not edit the original. Stack updates overwrite the provided flows.
1.  In the copy, add a **Set contact attributes** block before the block named **Invoke the core VMX3 module** and set the user-defined attributes that the test calls for.
1.  Publish the copy and assign it to a second phone number, or temporarily to your test number.

## Smoke test
Run this first. It takes about 10 minutes and confirms the main path works.

| ID | Steps | Expected result |
|---|---|---|
| **S-1** | Check the CloudFormation stack and all nested stacks. | Every stack shows **CREATE_COMPLETE** or **UPDATE_COMPLETE**. |
| **S-2** | Call the test number. Choose a delivery mode you enabled, then **1** (agent). Decline the AI summary. Leave a 10 to 15 second voicemail that includes a few clearly spoken sentences, and hang up. | You hear the greeting, a tone, and can record. |
| **S-3** | Wait 5 minutes. Check the recordings bucket. | A `.wav` file named for the contact ID exists under today's date. |
| **S-4** | Check the transcripts bucket. | A `.json` file with the same contact ID exists. |
| **S-5** | Check for delivery (task in the agent workspace, guided task, or email). | The voicemail arrives with the correct transcript. |

If any step fails, go to [Troubleshooting](vmx_troubleshooting.md) and the checks in the [common verification steps](#common-verification-steps).

## Common verification steps
Every voicemail test ends with these checks. They are referenced throughout as **[V]**.

| Check | How | Expected |
|---|---|---|
| **V-1** Recording created | Recordings bucket, `YYYY/MM/DD/<contact ID>.wav` | Present. The audio contains only the voicemail (not the menus and prompts). |
| **V-2** Transcript created | Transcripts bucket, same prefix, `.json` | Present. The text matches what you said. |
| **V-3** Processing logs | CloudWatch logs for the Recording Processor and Packager | Recording Processor logs **Process Complete: Voicemail Message extracted and saved**. Packager logs **VM successfully written**. No errors. |
| **V-4** Transcription job cleaned up | Amazon Transcribe console | The `vmx3_<contact ID>` job no longer exists. |
| **V-5** Flag reset | Contact search > the contact > Attributes | `vmx3_flag` is `0`. Other `vmx3_` attributes (`vmx3_from`, `vmx3_queue_arn`, `vmx3_lang`, `vmx3_mode`, `vmx3_timestamp`) are present. |
| **V-6** Delivered once | The destination (agent workspace or inbox) | Exactly one voicemail for the contact. |

## Task delivery tests
**Requires:** **EnableVMToConnectTask** set to `yes`. The agent's routing profile must have Task enabled, and the queue must have Task selected.

| ID | Steps | Expected result |
|---|---|---|
| **T-1** Agent delivery | Test flow: **1** (task), **1** (agent). Decline AI. Leave a voicemail. Put the test agent in an available state. | A task named **Amazon Connect Voicemail** is routed to the test agent. Run **[V]**. |
| **T-2** Queue delivery | Test flow: **1**, **2** (queue). Leave a voicemail. | The task is placed in the test queue and offered to available agents in that queue. Run **[V]**. |
| **T-3** Task contents (no AI) | Open the task from T-1. | The description is the transcript. The task references show **Date Received**, **Source Queue**, **Voicemail Transcript**, **GenAI Summary** (shows that the summary is not enabled), and **Playback URL**. Expand **Show all task information** and confirm attributes such as `vmx3_callback_number` are present. |
| **T-4** Playback link | Select the **Playback URL** reference. | The recording opens and plays in the browser. |
| **T-5** Link expiration | Inspect the URL. The `X-Amz-Expires` value equals **TaskRecordingLinksExpireInXDays** × 86400 seconds (for example, 86400 for 1 day). | The value matches your parameter. After the period passes, the link no longer works. |
| **T-6** Preferred agent routing | Leave an agent voicemail (**1**, **1**) while the test agent is **not** available. Then make the agent available. | The task waits and is delivered to that agent. It is not delivered to other agents. |
| **T-7** Long transcript | Speak continuously for about 50 seconds, so the transcript is longer than 2,048 characters if possible. | The task description and the **Voicemail Transcript** reference are cut at 2,048 characters and end with **...(truncated)**. |
| **T-8** Custom task flow | Using a [cloned test flow](#testing-options-that-the-test-flow-does-not-set), set `vmx3_task_flow` to the ID of a custom task flow. | The task is processed by your custom flow (confirm in the flow logs). |
| **T-9** Workload type | Open the contact record of the task from T-1. | The task's workload type is `vmx3`, set by the **Set WorkloadType** block in the task flow. The location of this value in the admin site depends on your instance's contact search options. If it is not visible, check the flow logs for the **Set WorkloadType** block. |
| **T-10** Routing profile with workload types | If you use workload-type concurrency: add `vmx3` to a test routing profile under **Task** and repeat T-1. | The task is delivered. Without a `vmx3` entry in a profile that uses workload types, the task stays queued. Review [the note in the task documentation](vmx_tasks.md). |

## Guided Task delivery tests
**Requires:** **EnableVMToConnectGuidedTask** set to `yes`, and agents who use the agent workspace (or a custom CCP with guides enabled).

| ID | Steps | Expected result |
|---|---|---|
| **G-1** Agent delivery | Test flow: **2** (guided), **1** (agent). Leave a voicemail. Make the test agent available. | A task arrives, and the agent sees the voicemail view. Run **[V]**. |
| **G-2** Queue delivery | Test flow: **2**, **2** (queue). | The task is routed to an agent in the queue. Run **[V]**. |
| **G-3** The view | Open the guided task. | The view shows the **Amazon Connect Voicemail** banner, the generative AI summary section, an audio player, an expandable **Voicemail Transcript** section, and an expandable **Voicemail Info** section containing **Voicemail Queue**, **Destination**, **From**, and **Date/Time**. The layout renders correctly. |
| **G-4** Audio player | Select play. | The audio plays. The browser's download option is hidden in the player. If the player renders incorrectly in your region, see the [media player fix](vmx_media_player_fix.md). |
| **G-5** Short-lived link | Leave the task open past the guided link lifetime and reload it. | A new link is generated each time the guided flow runs for the task. The link in a view that is already open stops working after it expires. |
| **G-6** Attributes | Expand the task information. | `vmx3_callback_number`, `vmx3_source_queue`, `vmx3_timestamp`, `vmx3_transcript`, and `vmx3_recording_key` are present. The task does not expose a long-lived presigned URL, and `vmx3_transcript` holds the full, untruncated transcript. |
| **G-7** Custom guided task flow | Using a [cloned test flow](#testing-options-that-the-test-flow-does-not-set), set `vmx3_guided_task_flow` to a custom flow ID. | The custom flow is used (confirm in the flow logs). |
| **G-8** Workload type and logging | Check the flow logs for the default guided task flow (**VMX3_Guided_Task_Flow_&lt;alias&gt;**) and the contact record. | Logs show **Turn on logging** then **Set WorkloadType**, and the contact's workload type is `vmx3`. |

## Email delivery tests
**Requires:** **EnableVMToEmail** set to `yes`, verified SES identities for the FROM and TO addresses, and (for agent email) the agent's email stored in the field chosen in **VMAgentAddressKey**.

### Recipients and templates
| ID | Steps | Expected result |
|---|---|---|
| **E-1** Agent email | Test flow: **3** (email), **1** (agent). | An email arrives at the test agent's address (the field selected in **VMAgentAddressKey**). The subject is **New Amazon Connect Voicemail** (with the default template). Run **[V]**. |
| **E-2** Queue email | Add a tag `vmx3_queue_email` with a valid address to the test queue (see [prerequisites](vmx_prerequistes.md)). Test flow: **3**, **2** (queue). | The email arrives at the queue tag address. |
| **E-3** Queue fallback | Remove the `vmx3_queue_email` tag from the queue and repeat E-2. | The email goes to the default TO address (**VMToEmailDefaultTo**). Restore the tag afterward. |
| **E-4** Default FROM | Check the message headers of any email. | The sender is the default FROM address (**VMToEmailDefaultFrom**). |
| **E-5** Email contents | Open an email. | With the default templates, the email shows the caller's number, the generative AI summary (or a message that it is not enabled), the transcript, and a link to the recording. The default agent template also addresses the agent by name. |
| **E-6** Recording link | Select the link. | The recording plays in the browser. |
| **E-7** Link expiration | Inspect the link. `X-Amz-Expires` equals **EmailRecordingLinksExpireInXDays** × 86400. | The value matches. |
| **E-8** Long transcript | Leave a long voicemail (see T-7). | The transcript in the email is truncated at 2,048 characters and ends with **...(truncated)**. |
| **E-9** Custom template | Create a template with the [VMXSESTool function](vmx_email.md) (**create** mode). In a [cloned test flow](#testing-options-that-the-test-flow-does-not-set), set `vmx3_email_template` to its name. | The email uses your template. Also test the **get**, **update**, and **delete** modes of the tool and confirm each returns a success message. |
| **E-10** Missing template variable | Use a template that references a contact attribute that does not exist. | Note the behavior. Delivery should still be attempted. If the email fails, the Packager log shows the error (see the [email troubleshooting](vmx_troubleshooting.md)). |

### Address overrides
These require a [cloned test flow](#testing-options-that-the-test-flow-does-not-set).

| ID | Attribute set in the flow | Destination | Expected result |
|---|---|---|---|
| **E-11** | `vmx3_email_to` = a different verified address | Agent | The email goes to the override address, not the agent's address. |
| **E-12** | `vmx3_email_to` = a different verified address | Queue | The email goes to the override address, not the queue tag address. |
| **E-13** | `vmx3_email_from` = a different verified address | Agent or queue | The email is sent from the override address. |
| **E-14** | `vmx3_email_to` = empty value | Agent | The email goes to the agent's address (no failure). |
| **E-15** | `vmx3_email_from` = empty value | Agent | The email is sent from the default FROM address (no failure). |
| **E-16** | `vmx3_email_to` = `not-an-email` (no `@`) | Agent | The email goes to the default TO address. |

### Email attachments
Attachments require two settings: the stack parameter and the contact attribute. These tests use a [cloned test flow](#testing-options-that-the-test-flow-does-not-set) that sets `vmx3_email_attach_voicemail`. Change the stack parameter between groups by updating the stack.

| ID | Stack parameter | `vmx3_email_attach_voicemail` | Expected result |
|---|---|---|---|
| **E-17** | `no` (default) | `true` | No attachment. The email has the link only. |
| **E-18** | `yes` | Not set | No attachment. |
| **E-19** | `yes` | `false` | No attachment. |
| **E-20** | `yes` | `True` (capital T) | No attachment. Only lowercase `true` enables attachments. |
| **E-21** | `yes` | Empty | No attachment. |
| **E-22** | `yes` | `true` | The email includes a `.wav` attachment named `<contact ID>.wav`, **and** still uses the template and includes the presigned link. |
| **E-23** | `yes` | `true` | Open the attachment. The audio plays, and matches the recording in S3. |
| **E-24** | `yes` | `true` with a custom template | The attachment is included and the custom template is used. |
| **E-25** | `yes` | `true`, with a voicemail longer than the 28 MB limit (see note) | The email is delivered **without** the attachment. The Packager log shows a warning about the attachment limit. |

> [!NOTE]
> The 28 MB limit is large. Recordings this size require a very long voicemail (the flow module must be modified to allow it, see [longer voicemails](vmx_long_messages.md)). If you cannot produce one, skip E-25 and confirm the behavior by reviewing the code and logs instead.

### SES failure behavior
| ID | Steps | Expected result |
|---|---|---|
| **E-26** Unverified recipient | In the SES sandbox, send to an unverified address (use `vmx3_email_to` in a cloned flow). | The Packager logs an SES error, and no email is delivered. The failure is visible in the logs, not silent. |
| **E-27** Delivery latency | Note the time from hanging up to receiving the email. | Typically a few minutes. Record the value for your environment. |

## In-queue voicemail tests
**Requires:** Task delivery enabled. See [in-queue voicemail](vmx_inqvm.md). The test flow option **4** uses the **VMX3_In_Queue_Option**, **VMX3_In_Queue_Agent_Whisper**, and **VMX3_In_Queue_Customer_Whisper** flows.

| ID | Steps | Expected result |
|---|---|---|
| **Q-1** Offer and accept | Test flow: **4**. You are transferred to the test queue with the in-queue experience. When offered, press **1** to leave a voicemail. Leave a message and hang up. | You hear the in-queue voicemail offer and, after accepting, the voicemail greeting and tone. A task is delivered to the test queue, with a generative AI summary (the test flow always requests one for in-queue voicemails, so Bedrock model access is needed, or the summary shows **Summarization Failed**). Run **[V]**. |
| **Q-2** Decline | Call, press **4**, and do **not** accept the offer. Stay in the queue. | The caller remains in queue and is not asked again repeatedly. The caller connects to an agent when one becomes available. No voicemail is created. |
| **Q-3** Agent becomes available during recording | Make the test agent available. Call, press **4**, accept the offer, and keep recording. | The agent whisper flow runs, `vmx3_flag` is reset to `0`, the customer hears that an agent is connecting, and the call connects. **No** voicemail task is created for that call. |
| **Q-4** Flag check | For Q-3, open the contact attributes. | `vmx3_flag` is `0`. |
| **Q-5** Delivery as a task | After Q-1, check the delivered task. | It is delivered as a standard task (the in-queue option sets task mode). |

## Options
### Generative AI summary
**Requires:** **EnableGenAISummary** set to `yes` and model access enabled in Amazon Bedrock (see the [prerequisites](vmx_prerequistes.md)).

| ID | Steps | Expected result |
|---|---|---|
| **A-1** Summary on | Test flow: choose a delivery mode, a destination, and press **1** when offered the AI summary. | The delivered voicemail includes a short summary (500 characters or fewer) that identifies the caller and callback number when the caller states them. |
| **A-2** Summary off | Decline the summary. | The delivery shows that the summary is not enabled for this voicemail. |
| **A-3** Stack default, summary on | Set **EnableGenAISummary** to `yes`. In a [cloned test flow](#testing-options-that-the-test-flow-does-not-set), remove the blocks that set `vmx3_do_genai_summary` so that the flow does not set it. Leave a voicemail. | A summary is generated, because the stack default applies when the contact has no `vmx3_do_genai_summary` attribute. |
| **A-3b** Stack default, summary off | Set **EnableGenAISummary** to `no` and repeat A-3 with the same cloned flow. | No summary is generated, and the voicemail is delivered with a message that the summary is not enabled. |
| **A-4** Bedrock failure | Remove model access (or use a test account without access) and request a summary. | The voicemail is still delivered, with **Summarization Failed** in place of the summary. Delivery is not blocked. |

### Language
| ID | Steps | Expected result |
|---|---|---|
| **L-1** Another language | In a [cloned test flow](#testing-options-that-the-test-flow-does-not-set), set `vmx3_lang` to another supported code (for example `es-US`) and speak in that language. | The transcript is in that language. |

### Message length
| ID | Steps | Expected result |
|---|---|---|
| **M-1** Maximum length | Speak continuously for longer than 60 seconds with the default module. | Recording stops at the module limit. The portion recorded is delivered. |
| **M-2** Longer messages | If you changed the flow module for longer voicemails ([instructions](vmx_long_messages.md)), leave a message close to your new maximum. | The voicemail is processed and delivered. In the Recording Processor logs, confirm there is no `Runtime.OutOfMemory` error. |

### Agent self-service
**Requires:** the configuration in [self-service voicemails](vmx_selfserve.md).

| ID | Steps | Expected result |
|---|---|---|
| **R-1** Worklist | Leave several voicemails (task delivery) while the test agent is in the self-service status. | The voicemails appear in the agent's **Worklist** and are not routed automatically. |
| **R-2** Assign | Select a voicemail, preview it, and choose **Assign to me**. | The task is routed to the agent and plays as normal. |

### Workload type
**Requires:** Task or Guided Task delivery enabled.

| ID | Steps | Expected result |
|---|---|---|
| **W-1** Value registered | In the admin site, go to **Routing** > **Predefined attributes** and open **connect:WorkloadType**. | The value `vmx3` is present, and your pre-existing values are still there. |
| **W-2** Custom resource | Check the CloudFormation **Resources** tab for **VMXWorkloadTypeRegistration**. | **CREATE_COMPLETE** (or **UPDATE_COMPLETE**). The `VMX3-WorkloadType-<alias>` logs show that the value was registered, or that it already existed. |
| **W-3** Idempotent update | Update the stack again with no changes. | The update succeeds, and no duplicate or error occurs for `vmx3`. |
| **W-4** Disabled modes | Deploy or update a stack with both task options set to `no`. | The `VMX3-WorkloadType-<alias>` function and the custom resource are not created. |

### Storage options
| ID | Steps | Expected result |
|---|---|---|
| **B-1** Lifecycle rules | In S3, open the recordings bucket > **Management**. | A lifecycle rule matching **ExpiredRecordingBehavior** is enabled (delete or Glacier) with the **RecordingsExpireInXDays** period. If the behavior is `keep`, no rule is active. You cannot wait for expiration during a test, so verify the configuration. |
| **B-2** Versioning | If **EnableBucketVersioning** is `yes`, check the recordings and transcripts buckets. | **Bucket Versioning** is enabled. |
| **B-3** Encryption | Open the bucket properties. | Server-side encryption is enabled (AES-256 by default). |
| **B-4** Customer-managed KMS | If you use customer-managed keys ([instructions](vmx_cmkms.md)), run the smoke test. | The Recording Processor, Transcriber, Presigner, and Packager can read the objects. A `kms:Decrypt` error in the logs means the roles need the key policy. |

## Failure and resilience tests
| ID | Steps | Expected result |
|---|---|---|
| **F-1** Hang up before recording | Call the test flow, choose options, and hang up during the greeting, **before** the tone. | No voicemail is created. Nothing is written to the buckets for that contact. |
| **F-2** Silence | Record a voicemail with no speech. | Processing completes. The delivered transcript is empty or very short, and no errors occur. |
| **F-3** Very short message | Say one word and hang up. | The voicemail is delivered. |
| **F-4** Transcription failure | If a transcription job fails (this is hard to force deliberately), watch the transcription error handler. | The voicemail is still delivered with a message that the transcription failed, and the recording link. Check the `VMX3-TranscribeErrorHandler-<alias>` logs. |
| **F-5** No duplicates | After a successful delivery, check that only one task or email exists for the contact. | One delivery per voicemail. The `vmx3_flag` reset prevents reprocessing of the same contact record. |
| **F-6** Concurrent voicemails | Place several calls at once (two or three phones). | Each voicemail is delivered once, with the correct recording and transcript. |
| **F-7** Missing attribute | In a cloned flow, omit `vmx3_queue_arn` and leave a voicemail. | The voicemail fails and the Recording Processor or Transcriber logs show the error. This confirms errors are visible in the logs. |
| **F-8** Presigner failure link | If the presigner fails, task and email deliveries continue with a link to the troubleshooting page instead of a recording link. | Check the Packager logs. The delivery should still occur. |

## Deployment lifecycle tests
### New installation
| ID | Steps | Expected result |
|---|---|---|
| **D-1** Resources | After **CREATE_COMPLETE**, review the nested stacks and resources. | Core, contact flows, Lambda functions, policy builder, triggers, and (for email) SES setup stacks all complete. |
| **D-2** Conditional resources | Compare the resources with your enabled modes. | Resources that depend on a disabled mode are not created (for example, no SES templates or `VMXSESTool` function when email is disabled, and no presigner when only guided tasks are enabled). |
| **D-3** Flows and view | In the admin site, search for flows starting with `VMX3`. | The test flow, core module, in-queue flows, example task flow, guided task flows, and player view exist as appropriate for your modes. |
| **D-4** Triggers | Review the Kinesis event source mapping on the Recording Processor and the EventBridge rules. | The mapping is enabled and the rules are active. |
| **D-5** Tags | Spot-check the Lambda functions, roles, and buckets. | Resources carry the `Solution: VMX3` tag. |

### Upgrade
Perform on a copy of your environment first. See [upgrading](vmx_upgrade.md).

| ID | Steps | Expected result |
|---|---|---|
| **U-1** Update | Update the stack with the new template and set the version field to the new version. | **UPDATE_COMPLETE** on the main stack and all nested stacks. |
| **U-2** Parameters retained | Review the stack parameters afterward. | Existing values are kept. The new **Enable Voicemail Recording as an Attachment with Email?** parameter is `no`. |
| **U-3** Regression | Run the smoke test and the tests for every mode you use. | Behavior matches what you saw before the upgrade, except for documented changes. |
| **U-4** Customizations | Check any customized flows, templates, or Lambda code. | Customizations to the provided flows and functions are overwritten by an upgrade. Reapply them from your notes. |
| **U-5** Email templates | If you use custom SES templates, send a test email with each. | Templates are still used for email delivery. |

### Uninstall
Perform on a test stack. See [uninstalling](vmx_uninstall.md).

| ID | Steps | Expected result |
|---|---|---|
| **X-1** Delete | Remove the test flow from phone numbers, empty or retain the buckets, and delete the stack. | The stack deletes. If buckets contain objects, delete them or choose to retain them for the nested core stack. |
| **X-2** Workload type retained | After deletion, open **connect:WorkloadType**. | The `vmx3` value is still there. This is intentional. |

## GovCloud tests
Run these in addition to the tests above for GovCloud deployments. See [GovCloud deployments](vmx_govcloud_deployments.md).

| ID | Steps | Expected result |
|---|---|---|
| **C-1** Package location | Confirm the deployment bucket is named `<prefix>vmx-source-us-gov-west-1` with the `vmx3/<version>/` folder. | Nested stacks create successfully from your bucket. |
| **C-2** Email permissions | Run the email tests. | Emails send. A permissions error in the Packager logs for SES means the policy ARN partition is wrong. |
| **C-3** Generative AI | Enable the summary and run A-1. | A summary is produced, or Bedrock reports that the model ID or access is wrong for GovCloud. Record which model ID is configured and the result. |
| **C-4** Workload type | Run W-1 and W-2. | The value is registered. If `connect:WorkloadType` is not available, the custom resource completes without error and the logs state that nothing was registered. |

## Security checks
| ID | Check | Expected result |
|---|---|---|
| **P-1** Bucket access | Try to open a recording in the bucket without credentials or a presigned URL. | Access is denied. |
| **P-2** Expired link | Use a task or email link after its expiration. | Access is denied. |
| **P-3** Attachments | Review [the email documentation](vmx_email.md). | Attached recordings can be saved and forwarded by recipients. Enable attachments only where that is acceptable. |
| **P-4** Log content | After testing, set **LambdaLoggingLevel** back to `INFO`. | Presigned URLs and contact data are no longer written to the logs. |
| **P-5** Least privilege | Review the IAM roles created by the stack. | Each function has its own role limited to what it needs. |

## Results log
Copy this table and record the result of each test.

| ID | Date | Result (Pass / Fail / Skipped) | Notes |
|---|---|---|---|
| S-1 to S-5 | | | |
| T-1 to T-10 | | | |
| G-1 to G-8 | | | |
| E-1 to E-27 | | | |
| Q-1 to Q-5 | | | |
| A-1 to A-4 (including A-3b), L-1, M-1, M-2 | | | |
| R-1, R-2 | | | |
| W-1 to W-4 | | | |
| B-1 to B-4 | | | |
| F-1 to F-8 | | | |
| D-1 to D-5, U-1 to U-5, X-1, X-2 | | | |
| C-1 to C-4 | | | |
| P-1 to P-5 | | | |

When a test fails, collect the contact ID, the time of the call, and the relevant CloudWatch log excerpts before you open an issue. See [getting support](vmx_support.md).
