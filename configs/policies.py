from aws_cdk import (
    aws_iam as _iam,  
    CfnJson,
    Aws
)


class RolePolicyStatements:
    
    def __init__(self):
        pass
    
   
    def amp_iamproxy_ingest_statement(self):
        policy_stmnt = [_iam.PolicyStatement(
                    actions=["aps:RemoteWrite", 
                             "aps:GetSeries", 
                             "aps:GetLabels",
                             "aps:GetMetricMetadata"
                            ],
                    effect=_iam.Effect.ALLOW,
                    resources=["*"],
                    sid="ingestpromteheusmetrics"
                    )]
        return policy_stmnt
    
    
    def amp_iamproxy_query_statement(self):
        policy_stmnt = [_iam.PolicyStatement(
                    actions=["aps:QueryMetrics",
                             "aps:GetSeries", 
                             "aps:GetLabels",
                             "aps:GetMetricMetadata"
                            ],
                    effect=_iam.Effect.ALLOW,
                    resources=["*"],
                    sid="querypromteheusmetrics"
                    )]
        return policy_stmnt
    

    def grafana_managed_statement(self, workspace_arn: str, amp_workspace_arn: str):
        policy_stmnt = [
            _iam.PolicyStatement(
                actions=[
                    "grafana:DescribeWorkspace",
                    "grafana:UpdateWorkspace",
                    "grafana:ListWorkspaces",
                ],
                effect=_iam.Effect.ALLOW,
                resources=[workspace_arn]
            ),
            _iam.PolicyStatement(
                actions=[
                    "aps:ListWorkspaces",
                    "aps:DescribeWorkspace",
                    "aps:QueryMetrics",
                    "aps:GetLabels",
                    "aps:GetSeries",
                    "aps:GetMetricMetadata"
                ],
                effect=_iam.Effect.ALLOW,
                resources=[amp_workspace_arn]
            ),
        ]
        return policy_stmnt

    
    def grafana_inline_statement(self, acc_id):
        policy_stmnt = [
                    _iam.PolicyStatement(
                        actions=[
                            "aps:ListWorkspaces",
                            "aps:DescribeWorkspace",
                            "aps:QueryMetrics",
                            "aps:GetLabels",
                            "aps:GetSeries",
                            "aps:GetMetricMetadata"
                            ],
                        effect=_iam.Effect.ALLOW,
                        resources=["*"]
                    ),
                    _iam.PolicyStatement(
                        actions=["sns:Publish"],
                        effect=_iam.Effect.ALLOW,
                        resources=[f"arn:aws:sns:*:{acc_id}:grafana*"]
                    ),
              ]               
        return policy_stmnt

   
    def eks_cluster_statement(self):
        policy_stmnt = [
            _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonEKSClusterPolicy")
        ]               
        return policy_stmnt

    
    def ecomm_pod_statement(self):
        policy_stmnt = [
            _iam.PolicyStatement(
                actions=[
                    "rds-db:DescribeDBClusters",
                    "rds-db:Connect",
                    "rds-db:DescribeDBInstances"
                ],
                effect=_iam.Effect.ALLOW,
                resources=["*"]
            ),
            _iam.PolicyStatement(
                actions=[
                    "secretsmanager:GetSecretValue",
                    "secretsmanager:DescribeSecret"
                ],
                effect=_iam.Effect.ALLOW,
                resources=[f"arn:aws:secretsmanager:{Aws.REGION}:{Aws.ACCOUNT_ID}:secret:*"]
            ),
            _iam.PolicyStatement(
                actions=[
                    "documentdb:Connect",
                    "documentdb:DescribeDBClusters",
                    "documentdb:Read",
                    "documentdb:Write"
                ],
                effect=_iam.Effect.ALLOW,
                resources=["*"]
            ),
            _iam.PolicyStatement(
                actions=[
                    "elasticache:Connect"
                ],
                effect=_iam.Effect.ALLOW,
                resources=[
                    f"arn:aws:elasticache:{Aws.REGION}:{Aws.ACCOUNT_ID}:serverlesscache:*"
                ]
            ),
            _iam.PolicyStatement(
                actions=[
                    "aoss:APIAccessAll"
                ],
                effect=_iam.Effect.ALLOW,
                resources=["*"]
            ),
            _iam.PolicyStatement(
                actions=[
                    "s3:GetObject",
                ],
                resources=[
                    f"arn:aws:s3:::all-purpose-utility/certs/ca-bundle.pem"
                ],
            ),

            _iam.PolicyStatement(
                actions=[
                    "s3:ListBucket",
                ],
                resources=[
                    f"arn:aws:s3:::all-purpose-utility"
                ],
                conditions={
                    "StringLike": {
                        "s3:prefix": [
                            "documents/",
                            "documents/*",
                        ]
                    }
                }
            ),
            _iam.PolicyStatement(
                actions=[
                    "s3:GetObject",
                ],
                resources=[
                    f"arn:aws:s3:::all-purpose-utility/documents/*"
                ],
            )
        ]
        return policy_stmnt


    def karp_node_statement(self):
        policy_stmnt = [
                    _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonEKSWorkerNodePolicy"),
                    _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonEKS_CNI_Policy"),
                    _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonEC2ContainerRegistryReadOnly"),
                    _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonSSMManagedInstanceCore"),
                    _iam.ManagedPolicy.from_aws_managed_policy_name("AmazonEKSVPCResourceController")
                ]               
        return policy_stmnt


    def karp_controller_statement(
            self,
            scope,
            clustername: str, 
            clusterarn: str,  
            queuearn: str, 
            region: str,
            karpenter_node_role_arn: str
        ):
        policy_stmnt = [
            _iam.PolicyStatement(
                sid="KarpenterEC2Launch",
                effect=_iam.Effect.ALLOW,
                actions=[
                    "ec2:CreateFleet",
                    "ec2:CreateLaunchTemplate",
                    "ec2:DeleteLaunchTemplate",
                    "ec2:RunInstances"
                ],
                resources=["*"]                 
            ),
            _iam.PolicyStatement(
                sid="KarpenterEC2Tagging",
                effect=_iam.Effect.ALLOW,
                actions=[
                    "ec2:CreateTags"
                ],
                resources=["*"],
                conditions={
                    "StringEquals": {        
                        f"aws:RequestTag/kubernetes.io/cluster/{clustername}": "owned"
                    },
                    "StringLike": {
                        "aws:RequestTag/karpenter.sh/nodepool": "*",
                    }
                }                        
            ),
            _iam.PolicyStatement(
                effect=_iam.Effect.ALLOW,
                actions=[
                    "ec2:CreateTags"
                ],
                resources=[f"arn:aws:ec2:{region}:{Aws.ACCOUNT_ID}:instance/*"],
                conditions={
                    "StringEquals": {        
                        f"aws:ResourceTag/kubernetes.io/cluster/{clustername}": "owned"
                    },
                    "StringLike": {
                        "aws:ResourceTag/karpenter.sh/nodepool": "*",
                    }
                }                       
            ),
            _iam.PolicyStatement(
                sid="KarpenterResourceDiscovery",
                effect=_iam.Effect.ALLOW,
                actions=[
                        "ec2:DescribeImages",             
                        "ec2:DescribeSubnets",
                        "ec2:DescribeSecurityGroups",
                        "ec2:DescribeLaunchTemplates",
                        "ec2:DescribeInstances",
                        "ec2:DescribeInstanceStatus",
                        "ec2:DescribeInstanceTypes",
                        "ec2:DescribeInstanceTypeOfferings",
                        "ec2:DescribeCapacityReservations",
                        "ec2:DescribeAvailabilityZones",                           
                        "ec2:DescribeSpotPriceHistory",
                        "pricing:GetProducts",
                        "ssm:GetParameter"
                    ],
                resources=["*"],       
            ),                 
            _iam.PolicyStatement(
                sid="ConditionalEC2Termination",
                effect=_iam.Effect.ALLOW,
                actions=["ec2:TerminateInstances"],
                resources=["*"],
                conditions={"StringLike": {"ec2:ResourceTag/karpenter.sh/nodepool": "*"}}
            ),
            _iam.PolicyStatement(
                sid="AllowPassingInstanceRole",
                effect=_iam.Effect.ALLOW,
                actions=["iam:PassRole"],
                resources=[
                    karpenter_node_role_arn,
                ],
                conditions={
                        "StringEquals": {
                            "iam:PassedToService": "ec2.amazonaws.com"
                        }}
            ),            
            _iam.PolicyStatement(
                sid="EKSClusterEndpointLookup",
                effect=_iam.Effect.ALLOW,
                actions=["eks:DescribeCluster"],
                resources=[clusterarn]
            ),
            _iam.PolicyStatement(
                sid="AllowScopedInstanceProfileCreationActions",
                effect=_iam.Effect.ALLOW,
                actions=["iam:CreateInstanceProfile"],
                resources=["*"],
                conditions={
                    "StringEquals": CfnJson(scope, "KarpenterCreateInstanceProfileCondition",
                    value={
                        f"aws:RequestTag/kubernetes.io/cluster/{clustername}": "owned",
                        "aws:RequestTag/topology.kubernetes.io/region": region
                    }
                ),
                "StringLike": {
                    "aws:RequestTag/karpenter.k8s.aws/ec2nodeclass": "*"
                },
                    }
            ),
            _iam.PolicyStatement(
                sid="AllowScopedInstanceProfileTagActions",
                effect=_iam.Effect.ALLOW,
                actions=["iam:TagInstanceProfile"],
                resources=["*"],
                conditions={
                    "StringEquals": CfnJson(scope, "KarpenterTagInstanceProfileCondition",
                        value={
                            f"aws:ResourceTag/kubernetes.io/cluster/{clustername}": "owned",
                            "aws:ResourceTag/topology.kubernetes.io/region": region,
                            f"aws:RequestTag/kubernetes.io/cluster/{clustername}": "owned",
                            "aws:RequestTag/topology.kubernetes.io/region": region
                        }
                    ),
                    "StringLike": {
                        "aws:ResourceTag/karpenter.k8s.aws/ec2nodeclass": "*",
                        "aws:RequestTag/karpenter.k8s.aws/ec2nodeclass": "*"
                    },
                }
            ),                   
            _iam.PolicyStatement(
                sid="AllowScopedInstanceProfileActions",
                effect=_iam.Effect.ALLOW,
                actions=[
                        "iam:AddRoleToInstanceProfile",
                        "iam:DeleteInstanceProfile",
                        "iam:RemoveRoleFromInstanceProfile"
                    ],
                resources=["*"],
                conditions={
                    "StringEquals": CfnJson(scope, "KarpenterInstanceProfileActionsCondition",
                        value={
                            f"aws:ResourceTag/kubernetes.io/cluster/{clustername}": "owned",
                            "aws:ResourceTag/topology.kubernetes.io/region": region
                        }
                    ),
                    "StringLike": {
                        "aws:ResourceTag/karpenter.k8s.aws/ec2nodeclass": "*"
                    },
                }
            ),
            _iam.PolicyStatement(
                sid="AllowInstanceProfileReadActions",
                effect=_iam.Effect.ALLOW,
                actions=[
                    "iam:GetInstanceProfile",
                    "iam:ListInstanceProfiles"
                ],
                resources=["*"]
            ),
            _iam.PolicyStatement(
                sid="KarpenterInterruptionQueue",
                effect=_iam.Effect.ALLOW,
                actions=[
                    "sqs:DeleteMessage",
                    "sqs:ReceiveMessage",
                    "sqs:GetQueueUrl",
                    "sqs:GetQueueAttributes"
                ],
                resources=[queuearn]
            )          
              ]       
        return policy_stmnt


    def alb_loadbalancer_statement(self):
        policy_stmnt = [
            _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "iam:CreateServiceLinkedRole",
            ],
            resources=["*"],
            conditions={
                "StringEquals": {
                    "iam:AWSServiceName": "elasticloadbalancing.amazonaws.com",
                }
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:DescribeAccountAttributes",
                "ec2:DescribeAddresses",
                "ec2:DescribeAvailabilityZones",
                "ec2:DescribeInternetGateways",
                "ec2:DescribeVpcs",
                "ec2:DescribeVpcPeeringConnections",
                "ec2:DescribeSubnets",
                "ec2:DescribeSecurityGroups",
                "ec2:DescribeInstances",
                "ec2:DescribeNetworkInterfaces",
                "ec2:DescribeTags",
                "ec2:GetCoipPoolUsage",
                "ec2:DescribeCoipPools",
                "ec2:GetSecurityGroupsForVpc",
                "ec2:DescribeIpamPools",
                "ec2:DescribeRouteTables",
                "elasticloadbalancing:DescribeLoadBalancers",
                "elasticloadbalancing:DescribeLoadBalancerAttributes",
                "elasticloadbalancing:DescribeListeners",
                "elasticloadbalancing:DescribeListenerCertificates",
                "elasticloadbalancing:DescribeSSLPolicies",
                "elasticloadbalancing:DescribeRules",
                "elasticloadbalancing:DescribeTargetGroups",
                "elasticloadbalancing:DescribeTargetGroupAttributes",
                "elasticloadbalancing:DescribeTargetHealth",
                "elasticloadbalancing:DescribeTags",
                "elasticloadbalancing:DescribeTrustStores",
                "elasticloadbalancing:DescribeListenerAttributes",
                "elasticloadbalancing:DescribeCapacityReservation",
            ],
            resources=["*"],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "cognito-idp:DescribeUserPoolClient",
                "acm:ListCertificates",
                "acm:DescribeCertificate",
                "iam:ListServerCertificates",
                "iam:GetServerCertificate",
                "waf-regional:GetWebACL",
                "waf-regional:GetWebACLForResource",
                "waf-regional:AssociateWebACL",
                "waf-regional:DisassociateWebACL",
                "wafv2:GetWebACL",
                "wafv2:GetWebACLForResource",
                "wafv2:AssociateWebACL",
                "wafv2:DisassociateWebACL",
                "shield:GetSubscriptionState",
                "shield:DescribeProtection",
                "shield:CreateProtection",
                "shield:DeleteProtection",
            ],
            resources=["*"],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:AuthorizeSecurityGroupIngress",
                "ec2:RevokeSecurityGroupIngress",
            ],
            resources=["*"],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:CreateSecurityGroup",
            ],
            resources=["*"],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:CreateTags",
            ],
            resources=[
                "arn:aws:ec2:*:*:security-group/*",
            ],
            conditions={
                "StringEquals": {
                    "ec2:CreateAction": "CreateSecurityGroup",
                },
                "Null": {
                    "aws:RequestTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:CreateTags",
                "ec2:DeleteTags",
            ],
            resources=[
                "arn:aws:ec2:*:*:security-group/*",
            ],
            conditions={
                "Null": {
                    "aws:RequestTag/elbv2.k8s.aws/cluster": "true",
                    "aws:ResourceTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "ec2:AuthorizeSecurityGroupIngress",
                "ec2:RevokeSecurityGroupIngress",
                "ec2:DeleteSecurityGroup",
            ],
            resources=["*"],
            conditions={
                "Null": {
                    "aws:ResourceTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:CreateLoadBalancer",
                "elasticloadbalancing:CreateTargetGroup",
            ],
            resources=["*"],
            conditions={
                "Null": {
                    "aws:RequestTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:CreateListener",
                "elasticloadbalancing:DeleteListener",
                "elasticloadbalancing:CreateRule",
                "elasticloadbalancing:DeleteRule",
            ],
            resources=["*"],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:AddTags",
                "elasticloadbalancing:RemoveTags",
            ],
            resources=[
                "arn:aws:elasticloadbalancing:*:*:targetgroup/*/*",
                "arn:aws:elasticloadbalancing:*:*:loadbalancer/net/*/*",
                "arn:aws:elasticloadbalancing:*:*:loadbalancer/app/*/*",
            ],
            conditions={
                "Null": {
                    "aws:RequestTag/elbv2.k8s.aws/cluster": "true",
                    "aws:ResourceTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:AddTags",
                "elasticloadbalancing:RemoveTags",
            ],
            resources=[
                "arn:aws:elasticloadbalancing:*:*:listener/net/*/*/*",
                "arn:aws:elasticloadbalancing:*:*:listener/app/*/*/*",
                "arn:aws:elasticloadbalancing:*:*:listener-rule/net/*/*/*",
                "arn:aws:elasticloadbalancing:*:*:listener-rule/app/*/*/*",
            ],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:ModifyLoadBalancerAttributes",
                "elasticloadbalancing:SetIpAddressType",
                "elasticloadbalancing:SetSecurityGroups",
                "elasticloadbalancing:SetSubnets",
                "elasticloadbalancing:DeleteLoadBalancer",
                "elasticloadbalancing:ModifyTargetGroup",
                "elasticloadbalancing:ModifyTargetGroupAttributes",
                "elasticloadbalancing:DeleteTargetGroup",
                "elasticloadbalancing:ModifyListenerAttributes",
                "elasticloadbalancing:ModifyCapacityReservation",
                "elasticloadbalancing:ModifyIpPools",
            ],
            resources=["*"],
            conditions={
                "Null": {
                    "aws:ResourceTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:AddTags",
            ],
            resources=[
                "arn:aws:elasticloadbalancing:*:*:targetgroup/*/*",
                "arn:aws:elasticloadbalancing:*:*:loadbalancer/net/*/*",
                "arn:aws:elasticloadbalancing:*:*:loadbalancer/app/*/*",
            ],
            conditions={
                "StringEquals": {
                    "elasticloadbalancing:CreateAction": [
                        "CreateTargetGroup",
                        "CreateLoadBalancer",
                    ],
                },
                "Null": {
                    "aws:RequestTag/elbv2.k8s.aws/cluster": "false",
                },
            },
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:RegisterTargets",
                "elasticloadbalancing:DeregisterTargets",
            ],
            resources=[
                "arn:aws:elasticloadbalancing:*:*:targetgroup/*/*",
            ],
        ),
        _iam.PolicyStatement(
            effect=_iam.Effect.ALLOW,
            actions=[
                "elasticloadbalancing:SetWebAcl",
                "elasticloadbalancing:ModifyListener",
                "elasticloadbalancing:AddListenerCertificates",
                "elasticloadbalancing:RemoveListenerCertificates",
                "elasticloadbalancing:ModifyRule",
                "elasticloadbalancing:SetRulePriorities",
                ],
            resources=["*"],
            ),
        ]
        return policy_stmnt

        
