from troposphere import (
    Template,
    Parameter,
    GetAtt,
    Output,
)

from troposphere.awslambda import Function, Code, Permission, Environment, Url
from troposphere.iam import Role, Policy
from troposphere.validators import boolean


class FunctionUrlPermission(Permission):
    # CloudFormation supports this property; troposphere 4.5.3 predates it.
    props = {**Permission.props, "InvokedViaFunctionUrl": (boolean, False)}


# CloudFormation-шаблон
t = Template()

image_uri = t.add_parameter(
    Parameter(
        "ImageURI",
        Description="Image URI for Lambda Function",
        Type="String",
    )
)

telegram_api_key_param = t.add_parameter(
    Parameter(
        "TelegramApiKey",
        Description="Telegram API Key",
        Type="String",
        NoEcho=True,
    )
)

timetable_csv = t.add_parameter(
    Parameter(
        "TimetableCsvGzip",
        Description="Group timetable CSV encoded as Base64 gzip",
        Type="String",
        NoEcho=True,
        MinLength=20,
        MaxLength=3500,
        AllowedPattern=r"^[A-Za-z0-9+/]+={0,2}$",
    )
)

execution_role = t.add_resource(
    Role(
        title="LambdaExecutionRole",
        AssumeRolePolicyDocument={
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }
            ],
        },
        Policies=[
            Policy(
                title="LambdaExecutionPolicy",
                PolicyName="LambdaExecutionPolicy",
                PolicyDocument={
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Effect": "Allow",
                            "Action": [
                                "logs:PutLogEvents",
                                "logs:CreateLogGroup",
                                "logs:CreateLogStream",
                            ],
                            "Resource": "arn:aws:logs:*:*:*",
                        },
                    ],
                },
            )
        ],
    )
)

lambda_fn = t.add_resource(
    Function(
        "LambdaFunction",
        PackageType="Image",
        Code=Code(
            ImageUri=image_uri.ref(),
        ),
        Environment=Environment(
            Variables={
                "TELEGRAM_API_KEY": telegram_api_key_param.ref(),
                "TIMETABLE_CSV_GZIP": timetable_csv.ref(),
            }
        ),
        Role=GetAtt(execution_role, "Arn"),
    )
)

t.add_resource(
    Permission(
        title="LambdaPermission",
        Action="lambda:InvokeFunctionUrl",
        FunctionUrlAuthType="NONE",
        FunctionName=lambda_fn.ref(),
        Principal="*",
    )
)

t.add_resource(
    FunctionUrlPermission(
        title="LambdaInvokeViaFunctionUrlPermission",
        Action="lambda:InvokeFunction",
        FunctionName=lambda_fn.ref(),
        InvokedViaFunctionUrl=True,
        Principal="*",
    )
)

lambda_url = t.add_resource(
    Url(
        title="LambdaFunctionUrl",
        AuthType="NONE",
        TargetFunctionArn=GetAtt(lambda_fn, "Arn"),
    )
)

t.add_output(
    Output(
        "LambdaFunctionUrl",
        Description="Lambda Function URL",
        Value=GetAtt(lambda_url, "FunctionUrl"),
    )
)

with open("telegram-bot-template.json", "w") as f:
    f.write(t.to_json())
