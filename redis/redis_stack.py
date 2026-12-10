from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_secretsmanager as sm,
    aws_elasticache as elasticache,
    Token,
    RemovalPolicy,
    CfnOutput
)
from constructs import Construct

class RedisClusterStack(Stack):

    def __init__(self, scope: Construct, construct_id: str, vpc: ec2.IVpc, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        
        redis_sg = ec2.SecurityGroup(
            self, "RedisSecurityGroup",
            vpc=vpc,
            security_group_name="redis-sg",
            description="Security group for Redis cache"
        )
        redis_sg.add_ingress_rule(
            peer=ec2.Peer.ipv4(vpc.vpc_cidr_block),
            connection=ec2.Port.tcp(6379),
            description="Allow inbound traffic on port 6379"
        )

        private_subnet_ids = [
            subnet.subnet_id for subnet in vpc.private_subnets
        ]

        if not private_subnet_ids:
            private_subnet_ids = [
                subnet.subnet_id for subnet in vpc.isolated_subnets
            ]

        redis_subnet_group = elasticache.CfnSubnetGroup(
            self, "RedisSubnetGroup",
            description="Subnet group for Redis cache",
            subnet_ids=private_subnet_ids,
            cache_subnet_group_name="redis-subnet-group"
        )

        redis_secret = sm.Secret(
            self, "RedisSecret",
            secret_name="redis-secret",
            generate_secret_string=sm.SecretStringGenerator(
                exclude_punctuation=True,
                password_length=16,
            )
        )

        redis_cluster = elasticache.CfnReplicationGroup(
            self, "RedisCluster",
            replication_group_description="Redis replication group",
            cache_node_type="cache.t3.micro",
            engine="redis",
            engine_version="7.1",
            port=6379,
            cache_subnet_group_name=redis_subnet_group.cache_subnet_group_name,
            security_group_ids=[redis_sg.security_group_id],
            automatic_failover_enabled=True,
            multi_az_enabled=True,
            num_cache_clusters=2,
            at_rest_encryption_enabled=True,
            transit_encryption_enabled=True,
            transit_encryption_mode="required",
            auth_token=redis_secret.secret_value.unsafe_unwrap()
        )
        redis_cluster.apply_removal_policy(RemovalPolicy.DESTROY)


        self.redis_endpoint = Token.as_string(redis_cluster.attr_primary_end_point_address)
        self.redis_port = Token.as_string(redis_cluster.attr_primary_end_point_port)
        self.redis_sg_id = redis_sg.security_group_id
        self.redis_secret_name = redis_secret.secret_name


        CfnOutput(self, "RedisEndpoint", value=self.redis_endpoint)
        CfnOutput(self, "RedisPort", value=self.redis_port)
        

    @property
    def redis_info(self) -> dict:
        return {
            "redis-endpoint": self.redis_endpoint,
            "redis-port": self.redis_port,
            "redis-sg-id": self.redis_sg_id,
            "redis-secret-name": self.redis_secret_name
        }

