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
import urllib.request
from botocore.config import Config
from botocore.exceptions import ClientError

# Establish logging configuration
logger = logging.getLogger()

# The Amazon Connect system predefined attribute that holds workload type values
WORKLOAD_TYPE_ATTRIBUTE = 'connect:WorkloadType'

# Core handler for the CloudFormation custom resource
def lambda_handler(event, context):

    # Debug lines for troubleshooting (the ResponseURL is a presigned URL, so it is never logged)
    logger.debug('Code Version: ' + current_version)
    logger.debug('VMX3 Package Version: ' + os.environ['package_version'])
    logger.debug({k: v for k, v in event.items() if k != 'ResponseURL'})

    # Establish the physical resource ID so it stays the same across create/update/delete
    properties = event.get('ResourceProperties', {})
    physical_id = event.get('PhysicalResourceId') or 'vmx3-workload-type-' + str(properties.get('InstanceId', 'unknown'))

    try:
        # Delete does nothing. The workload type value is intentionally left in place because
        # customers may sort or query contacts by it, and it may be used in routing profiles.
        if event['RequestType'] == 'Delete':
            logger.info('********** Delete requested: workload type value left in place **********')
            send_response(event, 'SUCCESS', physical_id, {'Message': 'Workload type value left in place'})
            return

        # Create and Update are the same operation: make sure the value exists
        result = ensure_workload_type(properties['InstanceId'], properties['WorkloadType'])
        send_response(event, 'SUCCESS', physical_id, result)

    except Exception as e:
        logger.error('********** Workload type registration failed **********')
        logger.error(e)
        send_response(event, 'FAILED', physical_id, {}, str(e))

# Adds the workload type value to the connect:WorkloadType attribute. Only the new value is sent: existing values
# on this system attribute cannot be overwritten, so they do not need to be included.
def ensure_workload_type(instance_id, workload_type):

    connect_client = boto3.client('connect', config=Config(
        connect_timeout=5,
        read_timeout=10,
        retries={'max_attempts': 5, 'mode': 'standard'}
    ))

    # 1. Read the existing values, only to avoid a pointless write if the value is already registered
    try:
        describe = connect_client.describe_predefined_attribute(
            InstanceId=instance_id,
            Name=WORKLOAD_TYPE_ATTRIBUTE
        )
        existing_values = describe['PredefinedAttribute'].get('Values', {}).get('StringList', [])
        logger.debug('Existing workload types: %s', existing_values)
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logger.warning('********** %s is not available for this instance or region. Nothing to register. **********', WORKLOAD_TYPE_ATTRIBUTE)
            return {'Message': WORKLOAD_TYPE_ATTRIBUTE + ' not available. No changes made.'}
        raise

    # 2. Already there (names are case-insensitive for uniqueness in Connect), so nothing to do
    if workload_type.lower() in [v.lower() for v in existing_values]:
        logger.info('********** Workload type already registered. No changes made. **********')
        return {'Message': 'Workload type already registered'}

    # 3. Write only the new value
    try:
        connect_client.update_predefined_attribute(
            InstanceId=instance_id,
            Name=WORKLOAD_TYPE_ATTRIBUTE,
            Values={'StringList': [workload_type]}
        )
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            logger.warning('********** %s is not available for this instance or region. Nothing to register. **********', WORKLOAD_TYPE_ATTRIBUTE)
            return {'Message': WORKLOAD_TYPE_ATTRIBUTE + ' not available. No changes made.'}
        raise

    logger.info('********** Workload type registered **********')
    return {'Message': 'Workload type registered'}

# Sends the result back to CloudFormation. Without this, the stack waits until the service timeout.
def send_response(event, status, physical_id, data, reason=None):

    response_url = event['ResponseURL']
    if not response_url.startswith('https://'):
        raise ValueError('ResponseURL must be https')

    body = json.dumps({
        'Status': status,
        'Reason': reason or 'See the CloudWatch logs for this function',
        'PhysicalResourceId': physical_id,
        'StackId': event['StackId'],
        'RequestId': event['RequestId'],
        'LogicalResourceId': event['LogicalResourceId'],
        'Data': data
    }).encode('utf-8')

    request = urllib.request.Request(response_url, data=body, method='PUT', headers={'Content-Type': ''})
    with urllib.request.urlopen(request, timeout=10) as result:
        logger.debug('CloudFormation response status: %s', result.status)
