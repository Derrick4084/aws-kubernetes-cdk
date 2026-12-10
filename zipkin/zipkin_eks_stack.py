import yaml
from aws_cdk import (
    Stack,
    Aws,
    aws_eks as eks
)
from constructs import Construct
from aws_cdk.lambda_layer_kubectl_v36 import KubectlV36Layer


class ZipkinEksStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
                eks_info: dict,
                os_endpoint: str,
                **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)


        cluster = eks.Cluster.from_cluster_attributes(
            self, "ImportedCluster",
            cluster_name=eks_info["cluster-name"],
            kubectl_role_arn=eks_info["cluster-kubectl-role-arn"],
            kubectl_layer=KubectlV36Layer(self, "zipkin-kubectl-layer")
        )
        
        with open("zipkin/zipkin-eks.yaml", "r") as f:
            manifests = [
                manifest
                for manifest in yaml.safe_load_all(
                    f.read().format(
                        os_endpoint=os_endpoint,
                        region=Aws.REGION
                    )                                                                                                 
                )
                if manifest is not None
            ]

        for i, zipkin_manifest in enumerate(manifests):
            cluster.add_manifest(f"ZipkinManifest{i}", zipkin_manifest)
        

    @property
    def zipkin_info(self) -> dict:
        return {
            "host": "zipkin-svc.ecomm",
            "port": "9411"
    }