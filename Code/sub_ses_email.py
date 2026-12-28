current_version = '2026.12.25'
'''
**********************************************************************************************************************
 *  Copyright 2020-2026 Amazon.com, Inc. or its affiliates. All Rights Reserved                                       *
 *                                                                                                                    *
 *  Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated      *
 *  documentation files (the "Software"), to deal in the Software without restriction, including without limitation   *
 *  the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and  *
 *  to permit persons to whom the Software is furnished to do so.                                                     *
 *                                                                                                                    *
 *  THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO  *
 *  THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE    *
 *  AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF         *
 *  CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS *
 *  IN THE SOFTWARE.                                                                                                  *
 **********************************************************************************************************************
'''

# Import required modules
import boto3
import json
import logging
import os

# Establish logging configuration
logger = logging.getLogger()

# WAV file magic bytes (RIFF header)
WAV_MAGIC_BYTES = b'RIFF'
WAV_FORMAT_MARKER = b'WAVE'

# SES limits the total message size to 40 MB after base64 encoding (which adds ~33%).
# Recordings larger than this are sent without the attachment.
MAX_ATTACHMENT_BYTES = 28 * 1024 * 1024

def _mask_pii(value, visible_chars=4):
    """Mask PII values, showing only the last few characters."""
    if not value or len(value) <= visible_chars:
        return '***'
    return '***' + value[-visible_chars:]

def _validate_email_domain(email_address):
    """Validate that the email target is in an allowed domain."""
    allowed_domains = os.environ.get('allowed_email_domains', '').split(',')
    allowed_domains = [d.strip().lower() for d in allowed_domains if d.strip()]
    if not allowed_domains:
        # If no allowlist configured, allow all (backward compatible)
        return True
    domain = email_address.split('@')[-1].lower()
    return domain in allowed_domains

def _validate_wav_file(audio_data):
    """Validate that the audio data has valid WAV file magic bytes."""
    if len(audio_data) < 12:
        return False
    # WAV files start with 'RIFF' and have 'WAVE' at offset 8
    return audio_data[:4] == WAV_MAGIC_BYTES and audio_data[8:12] == WAV_FORMAT_MARKER

def _attachment_requested(email_working_data):
    """Attach only when enabled at deployment AND the contact has vmx3_email_attach_voicemail set to true."""
    if os.environ.get('email_attach_voicemail', 'no') != 'yes':
        logger.debug('Voicemail attachments not enabled for this deployment')
        return False
    if email_working_data.get('vmx3_email_attach_voicemail') != 'true':
        logger.debug('vmx3_email_attach_voicemail not set to true for this contact')
        return False
    return True

def _build_attachment(function_payload):
    """Download the recording and return an SES attachment, or None if it cannot be attached."""
    s3_client = boto3.client('s3')
    recording_bucket = function_payload['function_data']['recording_bucket']
    recording_key = function_payload['function_data']['recording_key']

    # Check the size before downloading
    head = s3_client.head_object(Bucket=recording_bucket, Key=recording_key)
    if head['ContentLength'] > MAX_ATTACHMENT_BYTES:
        logger.warning('Recording is %s bytes, exceeding the %s byte attachment limit. Sending without attachment.', head['ContentLength'], MAX_ATTACHMENT_BYTES)
        return None

    audio_data = s3_client.get_object(Bucket=recording_bucket, Key=recording_key)['Body'].read()

    # Validate WAV file magic bytes
    if not _validate_wav_file(audio_data):
        logger.error('********** S3 object is not a valid WAV file. Sending without attachment. **********')
        return None

    return {
        'RawContent': audio_data,
        'FileName': recording_key.rsplit('/', 1)[-1],
        'ContentType': 'audio/wav',
        'ContentDisposition': 'ATTACHMENT',
        'ContentTransferEncoding': 'BASE64'
    }

def vmx3_to_ses_email(function_payload):

    # Debug lines for troubleshooting
    logger.debug('Payload keys: %s', list(function_payload.keys()))

    # Establish an empty container
    function_response = {}

    # 1. Establish clients and baseline data
    logger.debug('Beginning Voicemail to email')

    # Load clients
    try:
        ses_client = boto3.client('sesv2')
        logger.debug('********** Clients initialized **********')

    except Exception as e:
        logger.error('********** VMX Initialization Error: Could not establish needed clients **********')
        logger.error(e)
        raise Exception

    # Get baseline data
    email_working_data = function_payload['vmx_data']

    logger.debug('********** Sub: Voicemail Email Delivery Step 1 of 4 Complete **********')

    # 2. Do mode and address checks. Pull in defaults where necessary
    # Identify the proper address to send the email FROM
    if email_working_data.get('vmx3_email_from'):
        vmx3_email_from_address = email_working_data['vmx3_email_from']
    else:
        vmx3_email_from_address = os.environ['default_email_from']

    logger.debug('FROM ADDRESS: %s', _mask_pii(vmx3_email_from_address))

    # Identify the proper address to send the email TO
    if email_working_data.get('vmx3_email_to'):
        vmx3_email_target_address = email_working_data['vmx3_email_to']
    else:
        vmx3_email_target_address = os.environ['default_email_target']

    if '@' in vmx3_email_target_address:
        logger.info('Valid email address format')
    else:
        vmx3_email_target_address = os.environ['default_email_target']

    # Validate email target against domain allowlist
    if not _validate_email_domain(vmx3_email_target_address):
        logger.error('Email target domain not in allowlist: %s', vmx3_email_target_address.split('@')[-1])
        raise RuntimeError('Email target domain not permitted by allowlist')

    logger.debug('TO ADDRESS: %s', _mask_pii(vmx3_email_target_address))

    # Identify the template to use
    if email_working_data.get('vmx3_email_template'):
        vmx3_email_template = email_working_data['vmx3_email_template']
    elif email_working_data['vmx3_target'] == 'agent':
        vmx3_email_template = os.environ['default_agent_email_template']
    else:
        vmx3_email_template = os.environ['default_queue_email_template']

    logger.debug('TEMPLATE: ' + vmx3_email_template)

    # Make sure transcript fits in field and truncate if it does not.
    vmx3_transcript = email_working_data['vmx3_transcript_contents']
    if len(vmx3_transcript) > 2048:
        vmx3_short_transcript = vmx3_transcript[:2048] + ' ...(truncated)'
    else:
        vmx3_short_transcript = vmx3_transcript
    email_working_data.update({'vmx3_transcript_contents':vmx3_short_transcript})

    # Dump data to text for inclusion in SES template
    vmx3_email_data = json.dumps(email_working_data)

    logger.debug('********** Sub: Voicemail Email Delivery Step 2 of 4 Complete **********')

    # 3. Build the template content and attach the recording if requested
    email_template_content = {
        'TemplateName': vmx3_email_template,
        'TemplateData': vmx3_email_data
    }

    if _attachment_requested(email_working_data):
        try:
            attachment = _build_attachment(function_payload)
            if attachment:
                email_template_content.update({'Attachments': [attachment]})
                logger.info('********** Voicemail recording attached to email **********')
        except Exception as e:
            logger.error('********** Failed to attach recording. Sending without attachment. **********')
            logger.error(e)

    logger.debug('********** Sub: Voicemail Email Delivery Step 3 of 4 Complete **********')

    # 4. Send the email using SES
    try:
        send_email = ses_client.send_email(
            FromEmailAddress=vmx3_email_from_address,
            Destination={
                'ToAddresses': [
                    vmx3_email_target_address,
                ],
            },
            Content={
                'Template': email_template_content
            }
        )

        logger.debug('SES MessageId: %s', send_email.get('MessageId', 'N/A'))
        logger.debug('********** Sub: Voicemail Email Delivery Step 4 of 4 Complete **********')

        function_response.update({'result':'success','email': send_email})
        return function_response

    except Exception as e:
        logger.error('********** Failed to send email **********')
        logger.error(e)
        raise Exception
