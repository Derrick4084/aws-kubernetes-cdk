import json
from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_opensearchserverless as oss,
)
from constructs import Construct
from aws_cdk.lambda_layer_kubectl_v36 import KubectlV36Layer

 

class OpenSearchStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
                vpc: ec2.IVpc,
                eks_info: dict,
                 **kwargs
                ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        collection_name = "zipkin-traces"

        # 1. Encryption policy (required)index=0 reference-tracker>
        encryption_policy = oss.CfnSecurityPolicy(
            self, "EncryptionPolicy",
            name=f"{collection_name}-enc",
            type="encryption",
            policy=json.dumps({
                "Rules": [{
                    "ResourceType": "collection", 
                    "Resource": [f"collection/{collection_name}"]
                }],
                "AWSOwnedKey": True
            }, separators=(',', ':'))   # separators removes whitespaces
        )


        openserach_sg = ec2.SecurityGroup(
            self, "OpenSearchServiceSG",
            vpc=vpc,
            description="Security group for OpenSearch Service",
            security_group_name="opensearch-sg",
            allow_all_outbound=True
        )
        openserach_sg.add_ingress_rule(
            peer=ec2.Peer.ipv4(vpc.vpc_cidr_block),  # need eks_sg
            connection=ec2.Port.tcp(443),
            description="Allow HTTPS from VPC"
        ) 

        # 2. Network policy — VPC access
        vpc_endpoint = oss.CfnVpcEndpoint(
            self, "OSSVpcEndpoint",
            name=f"{collection_name}-vpce",
            vpc_id=vpc.vpc_id,
            subnet_ids=vpc.select_subnets(subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS).subnet_ids,
            security_group_ids=[openserach_sg.security_group_id]
        )

        network_policy = oss.CfnSecurityPolicy(
            self, "NetworkPolicy",
            name=f"{collection_name}-net",
            type="network",
            policy=json.dumps([{
                "Rules": [
                    {
                        "ResourceType": "collection", 
                        "Resource": [f"collection/{collection_name}"]
                    },
                    {
                        "ResourceType": "dashboard", 
                        "Resource": [f"collection/{collection_name}"]
                    }
                ],
                "SourceVPCEs": [vpc_endpoint.ref]
            }], separators=(',', ':'))   # separators removes whitespaces
        )

        # 3. Data access policy
        data_access_policy = oss.CfnAccessPolicy(
            self, "DataAccessPolicy",
            name=f"{collection_name}-access",
            type="data",
            policy=json.dumps([{
                "Rules": [
                    {
                        "ResourceType": "collection",
                        "Resource": [f"collection/{collection_name}"],
                        "Permission": [
                            "aoss:DescribeCollectionItems"
                        ]
                    },
                    {
                        "ResourceType": "index",
                        "Resource": [f"index/{collection_name}/*"],
                        "Permission": [
                            "aoss:CreateIndex",
                            "aoss:DescribeIndex",
                            "aoss:ReadDocument",
                            "aoss:WriteDocument",
                            "aoss:UpdateIndex"
                        ]
                    }
                ],
                "Principal": [
                    eks_info["ecomm-role-arn"]
                ]
            }], separators=(',', ':'))    # separators removes whitespaces
        )

        # 4. The collection
        collection = oss.CfnCollection(
            self, "Collection",
            name=collection_name,
            type="SEARCH",  # or "VECTORSEARCH" for LLM use cases
        )
        collection.add_dependency(encryption_policy)
        collection.add_dependency(network_policy)

        self.collection_endpoint = collection.attr_collection_endpoint
        