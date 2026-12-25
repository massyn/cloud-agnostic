# Testing

silverlining has two kinds of test: the unit tests, which need no cloud account, and the AWS check, which
runs against real AWS.

## Unit tests

Install the test extra and run pytest from the project folder:

```bash
pip install -e ".[test]"
pytest
```

The tests run every storage and secrets backend through the same checks. AWS is faked with moto, so the
unit tests never call AWS and need no credentials. Local-disk behaviour that only a real disk can show,
such as atomic writes under contention, has its own tests.

An app's own tests can skip silverlining's backends altogether. Pass fakes to `Cloud`, which takes keyword
arguments only:

```python
import silverlining

cloud = silverlining.Cloud(storage=my_fake_storage, secrets=my_fake_secrets)
```

A fake must subclass `silverlining.Storage` or `silverlining.Secrets`, and implement the abstract methods.

## AWS check

`examples/aws.py` writes, reads, lists, deletes and overwrites through S3, SSM and Secrets Manager, against a
real account:

```bash
pip install -e ".[test]"
python examples/aws.py
```

It needs:

- `SILVERLINING_TEST_BUCKET`, the test bucket. It is the only bucket the check uses.
- `AWS_REGION` and your own AWS sign-in, such as a profile or SSO.

Both names can go in a `.env` file. The check only touches names under `silverlining-test/`, and cleans up
after itself. Use a test account or a sandbox, not production.

## The AWS test stack

`etc/aws-test-stack.yaml` is a CloudFormation stack for the release workflow. It creates:

- a private, encrypted test bucket that expires leftover test files after a day;
- a role that GitHub Actions assumes through OIDC, limited to this repository's `main` branch and pull
  requests, and to names under `silverlining-test/`;
- the account's GitHub OIDC provider.

Deploy it once:

```bash
aws cloudformation deploy --template-file etc/aws-test-stack.yaml --stack-name silverlining-test --capabilities CAPABILITY_IAM
aws cloudformation describe-stacks --stack-name silverlining-test --query "Stacks[0].Outputs"
```

Add `--parameter-overrides CreateOidcProvider=false` if the account already has a GitHub OIDC provider. Save
the outputs as the GitHub Actions secrets `AWS_ROLE_ARN`, `AWS_REGION` and `SILVERLINING_TEST_BUCKET`. No
AWS access key is needed in GitHub.

A fork must set the `GitHubSubjectPrefix` parameter to its own repository's OIDC subject.
