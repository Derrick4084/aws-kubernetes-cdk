import yaml
from aws_cdk import (
    Stack,
    Aws,
    CfnResource,
    CfnDeletionPolicy,
    aws_eks as eks
)
from constructs import Construct
from aws_cdk.lambda_layer_kubectl_v36 import KubectlV36Layer


class EcommEksStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
                eks_info: dict,
                pg_info: dict,
                docdb_info: dict,
                llm_info: dict,
                microservices_info: dict,         
                redis_info: dict,                
                **kwargs
            ) -> None:
        super().__init__(scope, construct_id, **kwargs)


        # Function to set deletion policy to retain for all resources in a manifest
        def set_retain(manifest):
            for child in manifest.node.find_all():
                if isinstance(child, CfnResource):
                    child.cfn_options.deletion_policy = CfnDeletionPolicy.RETAIN


        

        cluster = eks.Cluster.from_cluster_attributes(
            self, "ImportedCluster",
            cluster_name=eks_info["cluster-name"],
            kubectl_role_arn=eks_info["cluster-kubectl-role-arn"],
            kubectl_layer=KubectlV36Layer(self, "ecomm-kubectl-layer")
        )



        external_secrets_ns = cluster.add_manifest(
            "ExternalSecretsNamespace",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": "external-secrets"},
            }
        )

       
        external_secrets_chart = cluster.add_helm_chart(
            "ExternalSecretsOperator",
            repository="https://charts.external-secrets.io",
            chart="external-secrets",
            release="external-secrets",
            namespace="external-secrets",
            create_namespace=False,
            values={
                "installCRDs": True,
                "serviceAccount": {
                    "create": False,
                    "name": "external-secrets",
                },
            },
        )
        external_secrets_chart.node.add_dependency(external_secrets_ns)


        ecomm_nc = cluster.add_manifest("ecomm-app-nodeclass", 
                yaml.safe_load(open("ecomm/ecomm-app-nc.yaml").read().format(
                    role_name=eks_info["karpenter-node-role-name"],
                    cluster_name=eks_info["cluster-name"],
        )))
        # ecomm_nc.node.add_dependency(self.karpenter)
        set_retain(ecomm_nc)


        ecomm_np = cluster.add_manifest("ecomm-app-nodepool", 
                        yaml.safe_load(open("ecomm/ecomm-app-np.yaml").read()))
        ecomm_np.node.add_dependency(ecomm_nc)
        set_retain(ecomm_np)

        with open("ecomm/image-pull.yaml", "r") as f:
            image_pull_yaml = f.read().replace(
                "{region}", Aws.REGION
            )

            image_pull_manifests = [
                manifest
                for manifest in yaml.safe_load_all(image_pull_yaml)
                if manifest is not None
            ]


        previous_manifest = None

        for i, image_pull_manifest in enumerate(image_pull_manifests):
            manifest = cluster.add_manifest(
                f"ImagePullManifest{i}", 
                image_pull_manifest
            )

            # Ensure External Secrets Operator and CRDs are installed first.
            manifest.node.add_dependency(external_secrets_chart)

            # Preserve the order of the YAML documents.
            if previous_manifest is not None:
                manifest.node.add_dependency(previous_manifest)

            previous_manifest = manifest
        
        image_pull_dependency = previous_manifest

        with open("ecomm/ecomm-service.yaml", "r") as f:
            ecomm_manifests = [
                ecomm_manifest
                for ecomm_manifest in yaml.safe_load_all(
                    f.read().format(
                        java_tool_options="-Xms512m -Xmx3200m -XX:+UseG1GC",
                        postgres_db_secret_name=pg_info["pg-secret-name"],
                        documentdb_secret_name=docdb_info["docdb-secret-name"],
                        redis_secret_name=redis_info["redis-secret-name"],
                        redis_host=redis_info["redis-endpoint"],
                        redis_port=redis_info["redis-port"],
                        zipkin_host=microservices_info["zipkin-host"],
                        zipkin_port=microservices_info["zipkin-port"],
                        
                    )
                )
                if ecomm_manifest is not None
            ]

        for i, ecomm_manifest in enumerate(ecomm_manifests):
            manifest = cluster.add_manifest(f"EcommManifest{i}", ecomm_manifest)
            if image_pull_dependency is not None:
                manifest.node.add_dependency(image_pull_dependency)
                # manifest.node.add_dependency(secret_store)

            
        with open("ecomm/mcp-service.yaml", "r") as f:
            mcp_manifests = [
                mcp_manifest
                for mcp_manifest in yaml.safe_load_all(
                    f.read().format(
                        java_tool_options="-Xms512m -Xmx1536m -XX:+UseG1GC",
                        weather_api_secret_name=microservices_info["weather-api-secret-name"],
                        zipkin_host=microservices_info["zipkin-host"],
                        zipkin_port=microservices_info["zipkin-port"],
                        qdrant_host=microservices_info["qdrant-host"],
                        qdrant_port=microservices_info["qdrant-port"],
                    )
                )
                if mcp_manifest is not None
            ]
        for i, mcp_manifest in enumerate(mcp_manifests):
            manifest = cluster.add_manifest(f"McpManifest{i}", mcp_manifest)
            if image_pull_dependency is not None:
                manifest.node.add_dependency(image_pull_dependency)
                # manifest.node.add_dependency(secret_store)

            
            
        with open("ecomm/rag-service.yaml", "r") as f:
            rag_manifests = [
                rag_manifest
                for rag_manifest in yaml.safe_load_all(
                    f.read().format(
                        java_tool_options="-Xms512m -Xmx1536m -XX:+UseG1GC",
                        postgres_db_secret_name=pg_info["pg-secret-name"],
                        mcp_host=microservices_info["mcp-host"],
                        mcp_port=microservices_info["mcp-port"],
                        embedding_host=llm_info["embedding-host"],
                        embedding_port=llm_info["embedding-port"],
                        model_host=llm_info["model-host"],
                        model_port=llm_info["model-port"],
                        qdrant_host=microservices_info["qdrant-host"],
                        qdrant_port=microservices_info["qdrant-port"],
                        zipkin_host=microservices_info["zipkin-host"],
                        zipkin_port=microservices_info["zipkin-port"],
                    )
                )
                if rag_manifest is not None
            ]   
        for i, rag_manifest in enumerate(rag_manifests):
            manifest = cluster.add_manifest(f"RagManifest{i}", rag_manifest)
            if image_pull_dependency is not None:
                manifest.node.add_dependency(image_pull_dependency)
                # manifest.node.add_dependency(secret_store)
            


        with open("ecomm/mail-service.yaml", "r") as f:
                    manifests = [
                        manifest
                        for manifest in yaml.safe_load_all(f)
                        if manifest is not None
                    ]
        cluster.add_manifest(
            "MailAppDeploymentManifest",
            *manifests
        )
