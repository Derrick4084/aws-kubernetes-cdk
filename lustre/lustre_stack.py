import yaml
from aws_cdk import (
    aws_ec2 as ec2,
    aws_s3 as s3,
    aws_eks as eks,
    Stack,
    aws_fsx as fsx,    
    RemovalPolicy
)
from constructs import Construct
from configs.roles import RoleStatements
from aws_cdk.lambda_layer_kubectl_v36 import KubectlV36Layer


   
class LustreStack(Stack):

    def __init__(
            self, 
            scope: Construct, 
            construct_id: str,
            vpc: ec2.IVpc,
            eks_info: dict, 
            **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)


        role_statements = RoleStatements()

        cluster = eks.Cluster.from_cluster_attributes(
            self, "ImportedCluster",
            cluster_name=eks_info["cluster-name"],
            kubectl_role_arn=eks_info["cluster-kubectl-role-arn"],
            kubectl_layer=KubectlV36Layer(self, "lustre-kubectl-layer")
        )

        fsx_lustre_ns = cluster.add_manifest(
            "FsxFileSystemNamespace",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": "fsx-lustre"},
            }
        )

        fsx_storage_sa = cluster.add_manifest(
            "ModelStorageServiceAccount",
            {
                "apiVersion": "v1",
                "kind": "ServiceAccount",
                "metadata": {
                    "name": "model-storage",
                    "namespace": "fsx-lustre",
                },
            }
        )

        
        data_bucket = s3.Bucket(
            self,
            "DataBucket",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True
        )
        data_bucket.node.add_dependency(fsx_lustre_ns)

        model_storage_role = role_statements.model_storage_pod_id_role_stmt(
            self, 
            fsx_bucket_arn=data_bucket.bucket_arn
        )
        model_storage_role.node.add_dependency(data_bucket)

        fsx_storage_pod_identity = eks.CfnPodIdentityAssociation(
                    self,
            "ModelStoragePodIdentityAssociation",
            cluster_name=eks_info["cluster-name"],
            namespace="fsx-lustre",
            service_account="model-storage",
            role_arn=model_storage_role.role_arn,
        )
        fsx_storage_pod_identity.node.add_dependency(model_storage_role)

   
        karpenter_sg = ec2.SecurityGroup.from_security_group_id(
            self, "KarpenterSecurityGroup",
            security_group_id=eks_info["karpenter-sg-id"]
        )
   
        # Create a security Group for FSx Lustre
        fsx_security_group = ec2.SecurityGroup(
            self, "FSxLustreSecurityGroup",
            vpc=vpc,
            description="Security group for FSx Lustre",
            security_group_name="fsx-lustre-sg"
        )   
        fsx_security_group.add_ingress_rule(
            peer=karpenter_sg,
            connection=ec2.Port.tcp(988),
            description="Allow Lustre traffic from Karpenter nodes"
        )
        fsx_security_group.add_ingress_rule(
            peer=karpenter_sg,
            connection=ec2.Port.tcp_range(1018, 1023),
            description="Allow Lustre traffic from Karpenter nodes"
        )



        lustre_subnet = vpc.private_subnets[0]
       
        model_file_system = fsx.LustreFileSystem(
            self, "ModelFsxLustreFileSystem",
            vpc=vpc,
            vpc_subnet=lustre_subnet,
            storage_capacity_gib=1200,
            file_system_type_version=fsx.FileSystemTypeVersion.V_2_15,
            security_group=fsx_security_group,
            # Configuration settings for Lustre
            lustre_configuration=fsx.LustreConfiguration(
                deployment_type=fsx.LustreDeploymentType.PERSISTENT_2,
                per_unit_storage_throughput=125,
                data_compression_type=fsx.LustreDataCompressionType.LZ4,
            ),
            removal_policy=RemovalPolicy.DESTROY
        )

        fsx.CfnDataRepositoryAssociation(
            self, "ModelDataRepositoryAssociation",
            file_system_id=model_file_system.file_system_id,
            file_system_path="/models",
            data_repository_path=f"s3://{data_bucket.bucket_name}/models",
            s3=fsx.CfnDataRepositoryAssociation.S3Property(
                auto_import_policy=fsx.CfnDataRepositoryAssociation.AutoImportPolicyProperty(
                    events=["NEW", "CHANGED", "DELETED"]
                ),
                auto_export_policy=fsx.CfnDataRepositoryAssociation.AutoExportPolicyProperty(
                    events=["NEW", "CHANGED", "DELETED"]
                )
            )
        )

        fsx.CfnDataRepositoryAssociation(
            self, "EmbeddingDataRepositoryAssociation",
            file_system_id=model_file_system.file_system_id,
            file_system_path="/embeddings",
            data_repository_path=f"s3://{data_bucket.bucket_name}/embeddings",
            s3=fsx.CfnDataRepositoryAssociation.S3Property(
                auto_import_policy=fsx.CfnDataRepositoryAssociation.AutoImportPolicyProperty(
                    events=["NEW", "CHANGED", "DELETED"]
                ),
                auto_export_policy=fsx.CfnDataRepositoryAssociation.AutoExportPolicyProperty(
                    events=["NEW", "CHANGED", "DELETED"]
                )
            )
        )


        # Persistant volume for LLM and embeddings model download
        model_pv = cluster.add_manifest("model-pv", 
                yaml.safe_load(open("lustre/lustre-pv.yaml").read().format(
                    fsx_id=model_file_system.file_system_id, 
                    fsx_dns_name=model_file_system.dns_name,
                    fsx_mount_name=model_file_system.mount_name
        )))
        model_pv.node.add_dependency(model_file_system)
    

        # Persistant volume claim for LLM and embeddings model storage
        model_pvc = cluster.add_manifest("model-pvc", 
                yaml.safe_load(open("lustre/lustre-pvc.yaml").read()))
        model_pvc.node.add_dependency(model_pv)


        self.fsx_id = model_file_system.file_system_id
        self.fsx_dns = model_file_system.dns_name
        self.fsx_mount_name = model_file_system.mount_name
        self.fsx_sg_id = fsx_security_group.security_group_id
        self.fsx_az = lustre_subnet.availability_zone
        self.fsx_bucket_arn = data_bucket.bucket_arn
        self.fsx_bucket_name = data_bucket.bucket_name


    @property
    def luster_info(self) -> dict:
        return {
            "fsx-id": self.fsx_id, 
            "fsx-dns-name": self.fsx_dns,
            "fsx-mount-name": self.fsx_mount_name,
            "fsx-bucket-arn": self.fsx_bucket_arn,
            "fsx-bucket-name": self.fsx_bucket_name,
            "fsx-sg-id": self.fsx_sg_id,
            "fsx-az": self.fsx_az      
        }














        


   
