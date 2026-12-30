# aws

| File | Where it goes |
| --- | --- |
| `ec2-s3-policy.json` | The inline policy on the server's IAM role (`marketing-driver-ec2`). Replace `YOUR-BUCKET-NAME` in both places. It lets the server read, write and delete files in that one bucket, and nothing else |
| `s3-lifecycle.json` | The bucket's lifecycle rules: delete database backups after 30 days, and clean up failed uploads after 7 days |

Step-by-step setup is in `../README.md`, "Set up once".
