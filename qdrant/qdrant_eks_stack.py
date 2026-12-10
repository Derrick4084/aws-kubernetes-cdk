import yaml
from aws_cdk import (
    Stack,
    aws_eks as eks,
)
from constructs import Construct
from aws_cdk.lambda_layer_kubectl_v36 import KubectlV36Layer


class QdrantEksStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
            eks_info: dict,
            **kwargs
        ) -> None:
        super().__init__(scope, construct_id, **kwargs)


        cluster = eks.Cluster.from_cluster_attributes(
            self, "ImportedCluster",
            cluster_name=eks_info["cluster-name"],
            kubectl_role_arn=eks_info["cluster-kubectl-role-arn"],
            kubectl_layer=KubectlV36Layer(self, "qdrant-kubectl-layer")
        )

   
        with open("qdrant/qdrant-eks.yaml", "r") as f:
            manifests = [
                manifest
                for manifest in yaml.safe_load_all(f)
                if manifest is not None
            ]
        cluster.add_manifest(
            "QdrantDeploymentManifest",
            *manifests
        )

    @property
    def qdrant_info(self) -> dict:
        return {
            "host": "qdrant-svc.ecomm",
            "port": "6334",
        }