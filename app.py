import os
import aws_cdk as cdk

from kubernetes.kubernetes_stack import EksStack
from vpc.vpc_stack import VpcStack
from spark.spark_stack import SparkStack
from lustre.lustre_stack import LustreStack
from ecomm.ecomm_eks_stack import EcommEksStack
from documentdb.documentdb_stack import DocumentDBStack
from postgres.postgres_stack import PostgresDBStack
from postgres.postgres_config_stack import PostgresDbConfigStack
from qdrant.qdrant_eks_stack import QdrantEksStack
from redis.redis_stack import RedisClusterStack
from zipkin.zipkin_eks_stack import ZipkinEksStack
from llm.llm_manifest_stack import LlmManifestStack
from tools.eks_tools_stack import EksToolsStack
from opensearch.opensearch_stack import OpenSearchStack




app = cdk.App()


env = cdk.Environment(
    account=os.getenv("CDK_DEFAULT_ACCOUNT"),
    region=os.getenv("CDK_DEFAULT_REGION"),
)

clustername = "eks-spark-llm"

llm_info = {
    "model-host": "vllm-svc",
    "model-port": "8081",
    "embedding-host": "embed-svc",
    "embedding-port": "8082"
}


microservices_info = {
    "ecomm-host": "ecomm-svc",
    "ecomm-port": "8079",
    "mcp-host": "mcp-svc",
    "mcp-port": "8075",
    "rag-host": "rag-svc",
    "rag-port": "8080",
    "redis-insights-host": "redis-insight-svc.ecomm-tools",
    "redis-insights-port": "5540",
    "qdrant-host": "qdrant-svc",
    "qdrant-port": "6334",
    "zipkin-host": "zipkin-svc",
    "zipkin-port": "9411",
    "mongo-express-host": "mongo-express-svc.ecomm-tools",
    "mongo-express-port": "8083",
    "weather-api-secret-name": "open-weather-api"
}

vpc_stack = VpcStack(
    app, 
    "Vpc", 
    env=env,
    description="VPC and flow logs for EKS cluster"
)

documentdb_stack = DocumentDBStack(
    app, 
    "DocumentDB", 
    vpc=vpc_stack.vpc, 
    env=env,
    description="DocumentDB cluster for microservices"
)

postgres_stack = PostgresDBStack(
    app, 
    "Postgres", 
    vpc=vpc_stack.vpc, 
    env=env,
    description="Postgres cluster for microservices"
)

postgres_config_stack = PostgresDbConfigStack(
    app,
    "PostgresConfig",
    vpc=vpc_stack.vpc,
    pg_info=postgres_stack.postgres_info,
    env=env,
    description="Postgres database configuration"
)

redis_stack = RedisClusterStack(
    app,
    "Redis",
    vpc=vpc_stack.vpc,
    env=env,
    description="Redis cluster for caching"
)

kubernetes_stack = EksStack(
    app, 
    "Eks", 
    vpc=vpc_stack.vpc,
    enable_alb=True,
    env=env,
    description="EKS cluster for Ecomm application and LLM capabilities"
)

lustre_stack = LustreStack(
    app, 
    "Lustre",
    vpc=vpc_stack.vpc,
    eks_info=kubernetes_stack.eks_info,
    env=env,
    description="Fsx Lustre filesystem for LLM storage"
)

opensearch_stack = OpenSearchStack(
    app,
    "OpenSearch",
    vpc=vpc_stack.vpc,
    eks_info=kubernetes_stack.eks_info,
    env=env,
    description="OpenSearch for EKS cluster"
)

qdrant_eks_stack = QdrantEksStack(
    app,
    "Qdrant",
    eks_info=kubernetes_stack.eks_info,
    env=env,
    description="Qdrant vector database for EKS cluster"
)

zipkin_eks_stack = ZipkinEksStack(
    app,
    "Zipkin",
    eks_info=kubernetes_stack.eks_info,
    os_endpoint=opensearch_stack.collection_endpoint,
    env=env,
    description="Zipkin observability for EKS cluster"
)

llm_manifest_stack = LlmManifestStack(
    app,
    "LlmLoader",
    eks_info=kubernetes_stack.eks_info,
    lustre_info=lustre_stack.luster_info,
    karpenter_chart=kubernetes_stack.karpenter,
    env=env,
    description="LLM and Embedding models download and deployment"
)

ecomm_stack = EcommEksStack(
    app,
    "EcommEks",
    eks_info=kubernetes_stack.eks_info,
    llm_info=llm_info,
    microservices_info=microservices_info,
    pg_info=postgres_stack.postgres_info,
    docdb_info=documentdb_stack.docdb_info,
    redis_info=redis_stack.redis_info,
    env=env,
    description="Ecomm application on EKS"
)

# --------------------------------------------------
# Layer 1: Network foundation
# --------------------------------------------------

# VpcStack has no dependencies.


# --------------------------------------------------
# Layer 2: Core infrastructure
# --------------------------------------------------

documentdb_stack.add_stack_dependency(vpc_stack)
postgres_stack.add_stack_dependency(vpc_stack)
redis_stack.add_stack_dependency(vpc_stack)
kubernetes_stack.add_stack_dependency(vpc_stack)

# --------------------------------------------------
# Layer 3: Postgres Database configuration
# --------------------------------------------------

postgres_config_stack.add_stack_dependency(postgres_stack)

# --------------------------------------------------
# Layer 4: Ecomm application dependencies
# --------------------------------------------------

lustre_stack.add_stack_dependency(kubernetes_stack)
opensearch_stack.add_stack_dependency(kubernetes_stack)
qdrant_eks_stack.add_stack_dependency(kubernetes_stack)
zipkin_eks_stack.add_stack_dependency(opensearch_stack)
zipkin_eks_stack.add_stack_dependency(kubernetes_stack)

# --------------------------------------------------
# Layer 5: LLM download and deployment
# --------------------------------------------------

llm_manifest_stack.add_stack_dependency(lustre_stack)
llm_manifest_stack.add_stack_dependency(kubernetes_stack)


# --------------------------------------------------
# Layer 6: Ecomm application deployment
# --------------------------------------------------

ecomm_stack.add_stack_dependency(llm_manifest_stack)
ecomm_stack.add_stack_dependency(qdrant_eks_stack)
ecomm_stack.add_stack_dependency(zipkin_eks_stack)

ecomm_stack.add_stack_dependency(documentdb_stack)
ecomm_stack.add_stack_dependency(postgres_stack)
ecomm_stack.add_stack_dependency(postgres_config_stack)
ecomm_stack.add_stack_dependency(redis_stack)
ecomm_stack.add_stack_dependency(opensearch_stack)
ecomm_stack.add_stack_dependency(kubernetes_stack)


# eks_tools_stack = EksToolsStack(
#     app,
#     "EcommAppTools",
#     cluster=kubernetes_stack.eks_cluster,
#     docdb_info=documentdb_stack.docdb_info,
#     redis_info=redis_stack.redis_info,
#     env=env,
#     description="Observation tools for EKS cluster"
# )
# eks_tools_stack.add_stack_dependency(ecomm_stack)


# spark_stack = SparkStack(
#     app, 
#     "Spark", 
#     cluster=kubernetes_stack.eks_cluster,
#     env=env,
#     description="Spark Operator for running spark workloads"
# )
# spark_stack.add_stack_dependency(kubernetes_stack)


app.synth()
