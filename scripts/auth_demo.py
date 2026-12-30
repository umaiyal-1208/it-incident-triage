"""Show that the live endpoint refuses unsigned requests and accepts IAM-signed ones."""
import json
import urllib.error
import urllib.request

import boto3

REGION, ENDPOINT = "ap-south-1", "it-triage-endpoint"
BODY = json.dumps({"text": "VPN connection drops and the network is very slow"}).encode()

url = f"https://runtime.sagemaker.{REGION}.amazonaws.com/endpoints/{ENDPOINT}/invocations"
request = urllib.request.Request(url, BODY, {"Content-Type": "application/json"})
try:
    urllib.request.urlopen(request, timeout=30)
    raise SystemExit("PROBLEM: the unsigned request was accepted")
except urllib.error.HTTPError as error:
    print(f"1. No credentials -> HTTP {error.code}: {error.read().decode()[:200]}")

print("2. Signed as", boto3.client("sts").get_caller_identity()["Arn"].split(":", 5)[-1])
response = boto3.client("sagemaker-runtime", region_name=REGION).invoke_endpoint(
    EndpointName=ENDPOINT, ContentType="application/json", Body=BODY)
print(f"   -> HTTP {response['ResponseMetadata']['HTTPStatusCode']}: {response['Body'].read().decode()}")
