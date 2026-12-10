from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_ec2 as ec2,
    CfnOutput,
    aws_rds as rds
)
from constructs import Construct
from appconstructs.postgres_db_config import PgDbProps, PostgresDbConfig
 

class PostgresDBStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
                 vpc: ec2.IVpc, 
                 **kwargs
                ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        
        # self.vpc = vpc

        # Create a Security Group for the PostgreSQL Database
        postgres_sg = ec2.SecurityGroup(self, "PostgresSG", 
            vpc=vpc,
            description="Security group for PostgreSQL database",
            security_group_name="PostgresDBSG"
        )
        
        # Add Ingress Rule to allow connections to the PostgreSQL Database from anywhere
        # TODO: Restrict this to specific IP ranges or VPC CIDR blocks
        # WARNING: This is not recommended for production environments
        postgres_sg.add_ingress_rule(
            peer=ec2.Peer.any_ipv4(),
            connection=ec2.Port.tcp(5432),
            description="Allow PostgreSQL access from anywhere"
        )

        # Create an Aurora PostgreSQL Cluster
        postgres_db_cluster = rds.DatabaseCluster(self, "PostgresDBCluster",
            engine=rds.DatabaseClusterEngine.aurora_postgres(version=rds.AuroraPostgresEngineVersion.VER_17_6),
            writer=rds.ClusterInstance.serverless_v2("writer"),
            serverless_v2_min_capacity=0.5,
            serverless_v2_max_capacity=2,
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
            ),
            security_groups=[postgres_sg],
            default_database_name="monolithservices",
            removal_policy=RemovalPolicy.DESTROY,
            cluster_identifier="postgres-cluster",
            credentials=rds.Credentials.from_generated_secret("postgres"),
            storage_encrypted=True,
            enable_data_api=True
        )


        self.pg_secret_name = postgres_db_cluster.secret.secret_name
        self.pg_security_group_id = postgres_sg.security_group_id
          

    @property
    def postgres_info(self) -> dict:
        return {
            "pg-secret-name": self.pg_secret_name,
            "pg-sg-id": self.pg_security_group_id
        }