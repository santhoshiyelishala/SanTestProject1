"pip3 install boto3"

import boto3
from botocore.exceptions import ClientError, NoCredentialsError, PartialCredentialsError

# ── put your AWS credentials here ────────────────
AWS_ACCESS_KEY_ID     = "your_access_key_id"
AWS_SECRET_ACCESS_KEY = "your_secret_access_key"
AWS_REGION            = "us-east-1"
# ─────────────────────────────────────────────────

def check_aws_credentials():
    print("=" * 50)
    print("        AWS Credential Checker")
    print("=" * 50)
    print(f"  Access Key : {AWS_ACCESS_KEY_ID[:8]}{'*' * (len(AWS_ACCESS_KEY_ID) - 8)}")
    print(f"  Region     : {AWS_REGION}")
    print("=" * 50)

    try:
        # Create session with provided credentials
        session = boto3.Session(
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )

        sts = session.client("sts")

        # Step 1 — Verify identity
        print("\n[1] Verifying AWS identity (STS)...")
        identity = sts.get_caller_identity()
        print(f"    ✅ Account ID  : {identity['Account']}")
        print(f"    ✅ User ARN    : {identity['Arn']}")
        print(f"    ✅ User ID     : {identity['UserId']}")

        # Step 2 — Check IAM user info
        print("\n[2] Fetching IAM user info...")
        iam = session.client("iam")
        try:
            user = iam.get_user()["User"]
            print(f"    ✅ Username    : {user['UserName']}")
            print(f"    ✅ Created     : {str(user['CreateDate'])[:10]}")
            print(f"    ✅ User ARN    : {user['Arn']}")
        except ClientError as e:
            print(f"    ℹ️  IAM user info not accessible: {e.response['Error']['Code']}")

        # Step 3 — List attached policies
        print("\n[3] Checking IAM permissions...")
        try:
            username = user["UserName"]
            policies = iam.list_attached_user_policies(UserName=username)["AttachedPolicies"]
            if policies:
                for p in policies:
                    print(f"    ✅ Policy      : {p['PolicyName']}")
            else:
                print(f"    ℹ️  No directly attached policies found")

            # Check group policies
            groups = iam.list_groups_for_user(UserName=username)["Groups"]
            if groups:
                for g in groups:
                    print(f"    ✅ Group       : {g['GroupName']}")
        except Exception as e:
            print(f"    ℹ️  Permission check skipped: {e}")

        # Step 4 — List S3 buckets
        print("\n[4] Testing S3 access...")
        try:
            s3 = session.client("s3")
            buckets = s3.list_buckets()["Buckets"]
            if buckets:
                print(f"    ✅ S3 Buckets  : {len(buckets)} found")
                for b in buckets[:5]:   # show first 5 only
                    print(f"       - {b['Name']}")
                if len(buckets) > 5:
                    print(f"       ... and {len(buckets) - 5} more")
            else:
                print(f"    ✅ S3 access works — no buckets found")
        except ClientError as e:
            print(f"    ℹ️  S3 not accessible: {e.response['Error']['Code']}")

        # Step 5 — List EC2 regions
        print("\n[5] Testing EC2 access...")
        try:
            ec2 = session.client("ec2")
            instances = ec2.describe_instances()["Reservations"]
            print(f"    ✅ EC2 access works — {len(instances)} instance(s) found")
        except ClientError as e:
            print(f"    ℹ️  EC2 not accessible: {e.response['Error']['Code']}")

        print("\n" + "=" * 50)
        print("  ✅ ALL CHECKS PASSED — credentials valid!")
        print("=" * 50)
        return True

    except NoCredentialsError:
        print(f"\n  ❌ NO CREDENTIALS FOUND")
        print(f"     Fix : Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY")
        return False

    except PartialCredentialsError:
        print(f"\n  ❌ INCOMPLETE CREDENTIALS")
        print(f"     Fix : Make sure both Access Key and Secret Key are set")
        return False

    except ClientError as e:
        code = e.response["Error"]["Code"]
        if code in ("InvalidClientTokenId", "AuthFailure"):
            print(f"\n  ❌ AUTHENTICATION FAILED")
            print(f"     Reason : Invalid Access Key ID")
            print(f"     Fix    : Check your AWS_ACCESS_KEY_ID")
        elif code == "SignatureDoesNotMatch":
            print(f"\n  ❌ AUTHENTICATION FAILED")
            print(f"     Reason : Wrong Secret Access Key")
            print(f"     Fix    : Check your AWS_SECRET_ACCESS_KEY")
        elif code == "ExpiredTokenException":
            print(f"\n  ❌ TOKEN EXPIRED")
            print(f"     Fix    : Generate new AWS credentials")
        elif code == "AccessDenied":
            print(f"\n  ⚠️  CREDENTIALS VALID but limited permissions")
            print(f"     Reason : {e.response['Error']['Message']}")
        else:
            print(f"\n  ❌ AWS ERROR : {code}")
            print(f"     Message : {e.response['Error']['Message']}")
        return False

    except Exception as e:
        print(f"\n  ❌ UNEXPECTED ERROR : {e}")
        return False


if __name__ == "__main__":
    check_aws_credentials()
