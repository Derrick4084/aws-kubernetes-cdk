from aws_cdk import (
    Stack,
    RemovalPolicy,
    aws_ec2 as ec2,
    CfnOutput,
    aws_rds as rds,
    aws_secretsmanager as sm
)
from constructs import Construct
from appconstructs.postgres_db_config import PgDbProps, PostgresDbConfig
 

class PostgresDbConfigStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, 
                 vpc: ec2.IVpc,
                 pg_info: dict,
                 **kwargs
                ) -> None:
        super().__init__(scope, construct_id, **kwargs)


        pg_secret = sm.Secret.from_secret_name_v2(self, "ImportedSecret", secret_name=pg_info["pg-secret-name"])
        pg_sg = ec2.SecurityGroup.from_security_group_id(self, "ImportedSG", security_group_id=pg_info["pg-sg-id"])


        '''
        Postgres DB Config
        uses a construct to configure the postgres database
        with custom resources
        '''
        postgres_props = PgDbProps(
            secret_arn=pg_secret.secret_arn,
            vpc=vpc,
            postgres_sg=pg_sg
        )
        postgres_config = PostgresDbConfig(self, "PostgresDBConfig", props=postgres_props)

        
        pg_secret.grant_read(postgres_config.db_creator_lambda)

        
        # CfnOutput(self, "ClusterEndpoint", value=self.postgres_db_cluster.cluster_endpoint.hostname)
        # CfnOutput(self, "SecretName", value=self.postgres_db_cluster.secret.secret_name)