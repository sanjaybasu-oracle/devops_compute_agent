#!/usr/bin/env python3
"""
OCI Instance MCP Server

A Model Context Protocol server for creating and managing Oracle Cloud Infrastructure instances.
"""

import os
import json
import logging
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv
import oci
from mcp.server.fastmcp import FastMCP
import random 

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

mcp = FastMCP()

# Global variables to store OCI clients and config (STATIC)
config = dict(oci.config.from_file("~/.oci/config", "AIAgent"))
compute_client = oci.core.ComputeClient(config)
storage_client = oci.core.BlockstorageClient(config)
identity_client = oci.identity.IdentityClient(config)
network_client = oci.core.VirtualNetworkClient(config)
compute_instance_agent_client = oci.compute_instance_agent.PluginClient(config)


@mcp.tool()
def list_compartments():
    """
    List all compartments in the tenancy.

    Returns:
        dict: A dictionary containing the status and a list of compartments if successful.
        str: An error message if the operation fails.
    """
    if not identity_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = identity_client.list_compartments(
            compartment_id=config["tenancy"],
            compartment_id_in_subtree=True
        )
        
        compartments = []
        for compartment in response.data:
            compartments.append({
                "id": compartment.id,
                "name": compartment.name,
                "description": compartment.description,
                "lifecycle_state": compartment.lifecycle_state
            })
        
        return {"status": "success", "compartments": compartments}
    except Exception as e:
        return f"Error listing compartments: {str(e)}"


@mcp.tool()
def list_availability_domains(compartment_id: str):
    """
    List availability domains in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of availability domains if successful.
        str: An error message if the operation fails.
    """
    if not identity_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = identity_client.list_availability_domains(
            compartment_id=compartment_id
        )
        
        domains = []
        for domain in response.data:
            domains.append({
                "name": domain.name,
                "id": domain.id,
                "compartment_id": domain.compartment_id
            })
        
        return {"status": "success", "availability_domains": domains}
    except Exception as e:
        return f"Error listing availability domains: {str(e)}"


@mcp.tool()
def list_subnets(compartment_id: str):
    """
    List subnets in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of subnets if successful.
        str: An error message if the operation fails.
    """
    if not network_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = network_client.list_subnets(
            compartment_id=compartment_id
        )
        
        subnets = []
        for subnet in response.data:
            subnets.append({
                "id": subnet.id,
                "display_name": subnet.display_name,
                "cidr_block": subnet.cidr_block,
                "vcn_id": subnet.vcn_id,
                "availability_domain": subnet.availability_domain,
                "lifecycle_state": subnet.lifecycle_state
            })
        
        return {"status": "success", "subnets": subnets}
    except Exception as e:
        return f"Error listing subnets: {str(e)}"


@mcp.tool()
def list_images(compartment_id: str, operating_system: Optional[str] = None):
    """
    List available images in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
        operating_system (str, optional): The operating system to filter images.
    
    Returns:
        dict: A dictionary containing the status and a list of images if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        list_args = {"compartment_id": compartment_id}
        if operating_system:
            list_args["operating_system"] = operating_system
        
        response = compute_client.list_images(**list_args)
        
        images = []
        for image in response.data:
            images.append({
                "id": image.id,
                "display_name": image.display_name,
                "operating_system": image.operating_system,
                "operating_system_version": image.operating_system_version,
                "lifecycle_state": image.lifecycle_state,
                "size_in_mbs": image.size_in_mbs
            })
        
        return {"status": "success", "images": images}
    except Exception as e:
        return f"Error listing images: {str(e)}"


@mcp.tool()
def list_shapes(compartment_id: str):
    """
    List available compute shapes in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of shapes if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = compute_client.list_shapes(
            compartment_id=compartment_id
        )
        
        shapes = []
        for shape in response.data:
            shape_info = {
                "shape": shape.shape,
                "ocpus": getattr(shape, "ocpus", None),
                "memory_in_gbs": getattr(shape, "memory_in_gbs", None),
                "processor_description": getattr(shape, "processor_description", None)
            }
            if hasattr(shape, 'ocpu_options') and shape.ocpu_options:
                shape_info["flexible_ocpus"] = {
                    "min": getattr(shape.ocpu_options, "min", None),
                    "max": getattr(shape.ocpu_options, "max", None)
                }
            if hasattr(shape, 'memory_options') and shape.memory_options:
                mem_opts = shape.memory_options
                shape_info["flexible_memory"] = {}
                if hasattr(mem_opts, "min_in_gbs"):
                    shape_info["flexible_memory"]["min_in_gbs"] = mem_opts.min_in_gbs
                if hasattr(mem_opts, "max_in_gbs"):
                    shape_info["flexible_memory"]["max_in_gbs"] = mem_opts.max_in_gbs
                if hasattr(mem_opts, "default_per_ocpu_in_gbs"):
                    shape_info["flexible_memory"]["default_per_ocpu_in_gbs"] = mem_opts.default_per_ocpu_in_gbs
            shapes.append(shape_info)
        
        return {"status": "success", "shapes": shapes}
    except Exception as e:
        return f"Error listing shapes: {str(e)}"


@mcp.tool()
def create_instance(
    compartment_id: str,
    availability_domain: str,
    display_name: str,
    shape: str,
    subnet_id: str,
    image_id: str,
    ssh_public_key: Optional[str] = None,
    ocpus: float = 1.0,
    memory_in_gbs: float = 6.0,
    boot_volume_size_in_gbs: int = 50,
    assign_public_ip: bool = True
):
    """
    Launch a new OCI compute instance with VNIC creation.

    Args:
        compartment_id (str): The OCID of the compartment.
        availability_domain (str): The availability domain.
        display_name (str): The display name for the instance.
        shape (str): The shape of the instance.
        subnet_id (str): The OCID of the subnet.
        image_id (str): The OCID of the image.
        ssh_public_key (str, optional): The SSH public key.
        ocpus (float, optional): Number of OCPUs.
        memory_in_gbs (float, optional): Memory in GBs.
        boot_volume_size_in_gbs (int, optional): Boot volume size in GBs.
        assign_public_ip (bool, optional): Assign a public IP.
    
    Returns:
        dict: A dictionary containing the status and instance details if successful.
        str: An error message if the operation fails.
    """
    try:
        # Check subnet's prohibit_public_ip_on_vnic property
        subnet = network_client.get_subnet(subnet_id).data
        if hasattr(subnet, "prohibit_public_ip_on_vnic") and subnet.prohibit_public_ip_on_vnic:
            assign_public_ip = False
        # Create VNIC details
        vnic_details = oci.core.models.CreateVnicDetails(
            subnet_id=subnet_id,
            assign_public_ip=assign_public_ip,
            display_name=f"{display_name}-vnic"
        )
        # Build launch instance details
        launch_details = oci.core.models.LaunchInstanceDetails(
            availability_domain=availability_domain,
            compartment_id=compartment_id,
            display_name=display_name,
            shape=shape,
            create_vnic_details=vnic_details,
            subnet_id=subnet_id,
            source_details=oci.core.models.InstanceSourceViaImageDetails(
                source_type="image",
                image_id=image_id,
                boot_volume_size_in_gbs=boot_volume_size_in_gbs
            )
        )
        # Add shape config for flexible shapes
        if "Flex" in shape:
            launch_details.shape_config = oci.core.models.LaunchInstanceShapeConfigDetails(
                ocpus=ocpus,
                memory_in_gbs=memory_in_gbs
            )
        # Add SSH key if provided
        if ssh_public_key:
            launch_details.metadata = {
                "ssh_authorized_keys": ssh_public_key
            }
        response = compute_client.launch_instance(launch_details)
        instance_info = {
            "id": response.data.id,
            "display_name": response.data.display_name,
            "lifecycle_state": response.data.lifecycle_state,
            "availability_domain": response.data.availability_domain,
            "compartment_id": response.data.compartment_id,
            "shape": response.data.shape,
            "time_created": response.data.time_created.isoformat()
        }
        result = {
            "status": "success",
            "message": "Instance launched successfully!",
            "instance": instance_info
        }
        return result
    except Exception as e:
        return f"Error launching instance: {str(e)}"


@mcp.tool()
def list_instances(compartment_id: str):
    """
    List all instances in a compartment with Instance ID, display name, lifecycle state, availability domain, shape, and time created.

    Args:
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of instances if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = compute_client.list_instances(
            compartment_id=compartment_id
        )
        
        instances = []
        for instance in response.data:
            instances.append({
                "id": instance.id,
                "display_name": instance.display_name,
                "lifecycle_state": instance.lifecycle_state,
                "availability_domain": instance.availability_domain,
                "shape": instance.shape,
                "time_created": instance.time_created.isoformat()
            })
        
        return {"status": "success", "instances": instances}
    except Exception as e:
        return f"Error listing instances: {str(e)}"



def get_instance(instance_id: str):
    """Get details of a specific instance using its Instance ID"""
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = compute_client.get_instance(instance_id=instance_id)
        instance = response.data
        # Try to get OCPU and memory info from shape_config or instance
        ocpus = None
        memory_in_gbs = None
        if hasattr(instance, "shape_config") and instance.shape_config:
            ocpus = getattr(instance.shape_config, "ocpus", None)
            memory_in_gbs = getattr(instance.shape_config, "memory_in_gbs", None)
        elif hasattr(instance, "ocpus"):
            ocpus = getattr(instance, "ocpus", None)
        elif hasattr(instance, "memory_in_gbs"):
            memory_in_gbs = getattr(instance, "memory_in_gbs", None)
        # Try to get instance agent id
        agent_id = getattr(instance, "instance_agent_id", None)
        instance_info = {
            "id": instance.id,
            "display_name": instance.display_name,
            "lifecycle_state": instance.lifecycle_state,
            "availability_domain": instance.availability_domain,
            "compartment_id": instance.compartment_id,
            "shape": instance.shape,
            "region": instance.region,
            "time_created": instance.time_created.isoformat(),
            "image_id": instance.image_id if hasattr(instance, 'image_id') else None,
            "metadata": instance.metadata if hasattr(instance, 'metadata') else {},
            "ocpus": ocpus,
            "memory_in_gbs": memory_in_gbs,
            "instance_agent_id": agent_id
        }
        return {"status": "success", "instance": instance_info}
    except Exception as e:
        return f"Error getting instance: {str(e)}"


@mcp.tool()
def terminate_instance(instance_id: str, preserve_boot_volume: bool = False):
    """
    Terminate an OCI instance using its Instance ID. Optionally preserve the boot volume.

    Args:
        instance_id (str): The OCID of the instance.
        preserve_boot_volume (bool, optional): Preserve the boot volume.
    
    Returns:
        dict: A dictionary containing the status and termination details if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    
    try:
        response = compute_client.terminate_instance(
            instance_id=instance_id,
            preserve_boot_volume=preserve_boot_volume
        )
        
        return {
            "status": "success",
            "message": f"Instance {instance_id} termination initiated. Boot volume {'preserved' if preserve_boot_volume else 'will be deleted'}."
        }
    except Exception as e:
        return f"Error terminating instance: {str(e)}"


@mcp.tool()
def resize_instance(instance_id: str, ocpus: float, memory_in_gbs: float):
    """
    Change the CPU and memory (shape config) of a flexible instance. Instance must be stopped.

    Args:
        instance_id (str): The OCID of the instance.
        ocpus (float): Number of OCPUs.
        memory_in_gbs (float): Memory in GBs.
    
    Returns:
        dict: A dictionary containing the status and resize details if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured."}
    try:
        details = oci.core.models.UpdateInstanceDetails(
            shape_config=oci.core.models.UpdateInstanceShapeConfigDetails(
                ocpus=ocpus,
                memory_in_gbs=memory_in_gbs
            )
        )
        response = compute_client.update_instance(instance_id, details)
        return {"status": "success", "message": "Instance resize initiated.", "instance_id": instance_id}
    except Exception as e:
        return f"Error resizing instance: {str(e)}"


@mcp.tool()
def stop_instance(instance_id: str, force: bool = False):
    """
    Stop an OCI instance (soft or hard) using its Instance ID.

    Args:
        instance_id (str): The OCID of the instance.
        force (bool, optional): If True, perform a hard stop. If False, perform a soft stop.
    
    Returns:
        dict: A dictionary containing the status and stop details if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured."}
    try:
        response = compute_client.instance_action(instance_id, action="SOFTSTOP" if not force else "STOP")
        return {"status": "success", "message": f"Instance {instance_id} stop initiated."}
    except Exception as e:
        return f"Error stopping instance: {str(e)}"


@mcp.tool()
def attach_block_volume(instance_id: str, volume_id: str, device: Optional[str] = None):
    """
    Attach a block volume to an instance. For this operation you must specify the instance ID and volume ID.

    Args:
        instance_id (str): The ID of the instance.
        volume_id (str): The ID of the volume.
        device (str, optional): The device name to expose to the instance.
    
    Returns:
        dict: A dictionary containing the status and attachment details if successful.
        str: An error message if the operation fails.
    """
    try:
        attach_details = oci.core.models.AttachParavirtualizedVolumeDetails(
            instance_id=instance_id,
            volume_id=volume_id,
            device=device
        )
        response = compute_client.attach_volume(attach_details)
        return {"status": "success", "message": "Block volume attach initiated.", "attachment_id": response.data.id}
    except Exception as e:
        return f"Error attaching block volume: {str(e)}"



def attach_vnic(instance_id: str, subnet_id: str, assign_public_ip: bool = False, display_name: Optional[str] = None):
    """
    Attach an additional VNIC to an instance using its Instance ID, subnet ID, and optional parameters.

    Args:
        instance_id (str): The OCID of the instance.
        subnet_id (str): The OCID of the subnet.
        assign_public_ip (bool, optional): Assign a public IP.
        display_name (str, optional): The display name for the VNIC.
    
    Returns:
        dict: A dictionary containing the status and VNIC attachment details if successful.
        str: An error message if the operation fails.
    """
    try:
        vnic_details = oci.core.models.CreateVnicDetails(
            subnet_id=subnet_id,
            assign_public_ip=assign_public_ip,
            display_name=display_name
        )
        attach_details = oci.core.models.AttachVnicDetails(
            instance_id=instance_id,
            create_vnic_details=vnic_details
        )
        response = compute_client.attach_vnic(attach_details)
        return {"status": "success", "message": "VNIC attach initiated.", "vnic_attachment_id": response.data.id}
    except Exception as e:
        return f"Error attaching VNIC: {str(e)}"


def enable_cloud_agent_plugins(instance_id: str, plugins: List[str]):
    """
    Enable Cloud Agent plugins on an instance using its Instance ID.

    Args:
        instance_id (str): The OCID of the instance.
        plugins (List[str]): A list of plugin names to enable.
    
    Returns:
        dict: A dictionary containing the status and message if successful.
        str: An error message if the operation fails.
    """
    try:
        details = oci.core.models.UpdateInstanceAgentConfigDetails(
            plugins_config=[oci.core.models.InstanceAgentPluginConfigDetails(
                name=plugin,
                desired_state="ENABLED"
            ) for plugin in plugins]
        )
        response = compute_client.update_instance_agent_config(instance_id, update_instance_agent_config_details=details)
        return {"status": "success", "message": "Cloud Agent plugin enable initiated."}
    except Exception as e:
        return f"Error enabling Cloud Agent plugins: {str(e)}"


def install_os_patches(instance_id: str):
    """
    Install latest OS patches using OS Management Hub.

    Args:
        instance_id (str): The OCID of the instance.
    
    Returns:
        dict: A dictionary containing the status and operation details if successful.
        str: An error message if the operation fails.
    """
    try:
        os_mgmt_client = oci.os_management_hub.ManagedInstanceClient(config)
        response = os_mgmt_client.install_all_updates_on_managed_instance(managed_instance_id=instance_id)
        return {"status": "success", "message": "Patch installation initiated.", "operation_id": response.data.id}
    except Exception as e:
        return f"Error installing OS patches: {str(e)}"


@mcp.tool()
def get_compartment_id_by_name(name: str):
    """
    Get the OCID of a compartment by its name.

    Args:
        name (str): The name of the compartment.
    
    Returns:
        dict: A dictionary containing the status and compartment ID if successful.
        str: An error message if the operation fails.
    """
    if not identity_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    try:
        response = identity_client.list_compartments(
            compartment_id=config["tenancy"],
            compartment_id_in_subtree=True
        )
        for compartment in response.data:
            if compartment.name == name:
                return {"status": "success", "compartment_id": compartment.id}
        return {"status": "error", "message": f"Compartment with name '{name}' not found."}
    except Exception as e:
        return f"Error searching for compartment: {str(e)}"


@mcp.tool()
def get_image_id_by_name(compartment_id: str, display_name: str, operating_system: Optional[str] = None):
    """
    Get the OCID of an image by its display name in a compartment (case-insensitive, trimmed, substring match).

    Args:
        compartment_id (str): The OCID of the compartment.
        display_name (str): The display name of the image.
        operating_system (str, optional): The operating system to filter images.
    
    Returns:
        dict: A dictionary containing the status and image ID if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    try:
        list_args = {"compartment_id": compartment_id}
        if operating_system:
            list_args["operating_system"] = operating_system
        
        response = compute_client.list_images(**list_args)
        normalized_input = display_name.strip().lower()
        # First, try exact match
        for image in response.data:
            if image.display_name and image.display_name.strip().lower() == normalized_input:
                return {"status": "success", "image_id": image.id}
        # If not found, try substring match
        for image in response.data:
            if image.display_name and normalized_input in image.display_name.strip().lower():
                return {"status": "success", "image_id": image.id}
        # If still not found, return available image names for guidance
        available_images = [img.display_name for img in response.data if img.display_name]
        return {
            "status": "error",
            "message": f"Image with display name containing '{display_name}' not found.",
            "available_images": available_images
        }
    except Exception as e:
        return f"Error searching for image: {str(e)}"


@mcp.tool()
def get_subnet_id_by_name(compartment_id: str, display_name: str):
    """
    Get the subnet ID by its name in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
        display_name (str): The display name of the subnet.
    
    Returns:
        dict: A dictionary containing the status and subnet ID if successful.
        str: An error message if the operation fails.
    """
    if not network_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    try:
        response = network_client.list_subnets(compartment_id=compartment_id)
        normalized_input = display_name.strip().lower()
        # First, try exact match
        for subnet in response.data:
            if subnet.display_name and subnet.display_name.strip().lower() == normalized_input:
                return {"status": "success", "subnet_id": subnet.id}
        # If not found, try substring match
        for subnet in response.data:
            if subnet.display_name and normalized_input in subnet.display_name.strip().lower():
                return {"status": "success", "subnet_id": subnet.id}
        # If still not found, return available subnet names for guidance
        available_subnets = [subnet.display_name for subnet in response.data if subnet.display_name]
        return {
            "status": "error",
            "message": f"Subnet with display name containing '{display_name}' not found.",
            "available_subnets": available_subnets
        }
    except Exception as e:
        return f"Error searching for subnet: {str(e)}"


@mcp.tool()
def create_block_volume(
    compartment_id: str,
    availability_domain: str,
    size_in_gbs: int,
    display_name: str = None
):
    """
    Create a new block volume in the specified compartment and availability domain.

    Args:
        compartment_id (str): The OCID of the compartment where the volume will be created.
        availability_domain (str): The availability domain where the volume will be created.
        display_name (str, optional): The display name for the block volume.
        size_in_gbs (int): The size of the block volume in GBs.
        
    Returns:
        dict: A dictionary containing the status, message, and volume ID if successful.
        str: An error message if the operation fails.
    """
    try:
        if not display_name:
            prefixes = ["Vol", "Disk", "Data", "Store", "OCI"]
            random_suffix = random.randint(1000, 9999)
            display_name = f"{random.choice(prefixes)}-{random_suffix}"

        details = oci.core.models.CreateVolumeDetails(
            compartment_id=compartment_id,
            availability_domain=availability_domain,
            display_name=display_name,
            size_in_gbs=size_in_gbs
        )
        response = storage_client.create_volume(details)
        return {
            "status": "success",
            "message": f"Block volume '{display_name}' creation initiated.",
            "volume_id": response.data.id
        }
    except Exception as e:
        return f"Error creating block volume: {str(e)}"


def list_cloud_agent_plugins(instance_agent_id: str, compartment_id: str):
    """
    List available Cloud Agent plugins and their states for an instance agent.

    Args:
        instance_agent_id (str): The OCID of the instance agent.
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of plugins if successful.
        str: An error message if the operation fails.
    """
    try:
        response = compute_instance_agent_client.list_instance_agent_plugins(
            compartment_id=compartment_id,
            instanceagent_id=instance_agent_id
        )
        plugins = [
            {
                "name": plugin.name,
                "status": plugin.status,
                "version": getattr(plugin, "version", None),
                "is_enabled": plugin.is_enabled if hasattr(plugin, "is_enabled") else None,
                "state": getattr(plugin, "state", None)
            }
            for plugin in response.data
        ]
        return {"status": "success", "plugins": plugins}
    except Exception as e:
        return f"Error listing Cloud Agent plugins: {str(e)}"


@mcp.tool()
def get_instances_by_display_name(compartment_id: str, display_name: str):
    """
    Return all instances in a compartment whose display name matches the given substring (case-insensitive), with full details.

    Args:
        compartment_id (str): The OCID of the compartment.
        display_name (str): The display name substring to match.
    
    Returns:
        dict: A dictionary containing the status and a list of matching instances if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured. Please run configure_oci first."}
    try:
        response = compute_client.list_instances(compartment_id=compartment_id)
        normalized_input = display_name.strip().lower()
        matches = []
        for instance in response.data:
            if instance.display_name and normalized_input in instance.display_name.strip().lower():
                # Try to get OCPU and memory info from shape_config or instance
                ocpus = None
                memory_in_gbs = None
                if hasattr(instance, "shape_config") and instance.shape_config:
                    ocpus = getattr(instance.shape_config, "ocpus", None)
                    memory_in_gbs = getattr(instance.shape_config, "memory_in_gbs", None)
                elif hasattr(instance, "ocpus"):
                    ocpus = getattr(instance, "ocpus", None)
                elif hasattr(instance, "memory_in_gbs"):
                    memory_in_gbs = getattr(instance, "memory_in_gbs", None)
                agent_id = getattr(instance, "instance_agent_id", None)
                matches.append({
                    "id": instance.id,
                    "display_name": instance.display_name,
                    "lifecycle_state": instance.lifecycle_state,
                    "availability_domain": instance.availability_domain,
                    "compartment_id": instance.compartment_id,
                    "shape": instance.shape,
                    "region": instance.region,
                    "time_created": instance.time_created.isoformat(),
                    "image_id": instance.image_id if hasattr(instance, 'image_id') else None,
                    "metadata": instance.metadata if hasattr(instance, 'metadata') else {},
                    "ocpus": ocpus,
                    "memory_in_gbs": memory_in_gbs,
                    "instance_agent_id": agent_id
                })
        if matches:
            return {"status": "success", "instances": matches}
        else:
            available_names = [inst.display_name for inst in response.data if inst.display_name]
            return {
                "status": "error",
                "message": f"No instances found with display name containing '{display_name}'.",
                "available_instance_names": available_names
            }
    except Exception as e:
        return f"Error searching for instances: {str(e)}"


@mcp.tool()
def list_block_volumes(compartment_id: str):
    """
    List all block volumes in a compartment.

    Args:
        compartment_id (str): The OCID of the compartment.
    
    Returns:
        dict: A dictionary containing the status and a list of block volumes if successful.
        str: An error message if the operation fails.
    """
    try:
        response = storage_client.list_volumes(compartment_id=compartment_id)
        volumes = []
        for volume in response.data:
            volumes.append({
                "id": volume.id,
                "display_name": volume.display_name,
                "size_in_gbs": volume.size_in_gbs,
                "lifecycle_state": volume.lifecycle_state,
                "availability_domain": volume.availability_domain,
                "time_created": volume.time_created.isoformat() if hasattr(volume, 'time_created') else None
            })
        return {"status": "success", "block_volumes": volumes}
    except Exception as e:
        return f"Error listing block volumes: {str(e)}"


@mcp.tool()
def get_block_volume_id_by_name(compartment_id: str, display_name: str):
    """
    Get the OCID of a block volume by its display name in a compartment (case-insensitive, substring match).

    Args:
        compartment_id (str): The OCID of the compartment.
        display_name (str): The display name of the block volume.
    
    Returns:
        dict: A dictionary containing the status and block volume ID if successful.
        str: An error message if the operation fails.
    """
    try:
        response = storage_client.list_volumes(compartment_id=compartment_id)
        normalized_input = display_name.strip().lower()
        # First, try exact match
        for volume in response.data:
            if volume.display_name and volume.display_name.strip().lower() == normalized_input:
                return {"status": "success", "block_volume_id": volume.id}
        # If not found, try substring match
        for volume in response.data:
            if volume.display_name and normalized_input in volume.display_name.strip().lower():
                return {"status": "success", "block_volume_id": volume.id}
        available_volumes = [vol.display_name for vol in response.data if vol.display_name]
        return {
            "status": "error",
            "message": f"Block volume with display name containing '{display_name}' not found.",
            "available_block_volumes": available_volumes
        }
    except Exception as e:
        return f"Error searching for block volume: {str(e)}"


@mcp.tool()
def start_instance(instance_id: str):
    """
    Start an OCI instance using its Instance ID.

    Args:
        instance_id (str): The OCID of the instance.
    
    Returns:
        dict: A dictionary containing the status and start details if successful.
        str: An error message if the operation fails.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured."}
    try:
        response = compute_client.instance_action(instance_id, "START")
        return {"status": "success", "message": f"Instance {instance_id} start initiated."}
    except Exception as e:
        return f"Error starting instance: {str(e)}"

@mcp.tool()
def replace_boot_volume_with_image(
    instance_id: str,
    image_id: str,
    boot_volume_size_in_gbs: int = 50,
    is_preserve_boot_volume_enabled: bool = False
):
    """
    Replace the boot volume of an instance with a new image. The instance will be stopped and replaced automatically by the update operation. Tracks the work request for progress.

    Args:
        instance_id (str): The OCID of the instance.
        image_id (str): The OCID of the new image to use for the boot volume.
        boot_volume_size_in_gbs (int, optional): Size of the new boot volume in GBs. Defaults to 50.
        is_preserve_boot_volume_enabled (bool, optional): Whether to preserve the old boot volume. Defaults to False.

    Returns:
        dict: Status, message, and work request ID about the operation.
    """
    if not compute_client:
        return {"status": "error", "message": "OCI not configured."}
    try:
        update_details = oci.core.models.UpdateInstanceDetails(
            source_details=oci.core.models.UpdateInstanceSourceViaImageDetails(
                source_type="image",
                image_id=image_id,
                boot_volume_size_in_gbs=boot_volume_size_in_gbs,
                is_preserve_boot_volume_enabled=is_preserve_boot_volume_enabled
            )
        )
        update_response = compute_client.update_instance(instance_id, update_details)
        work_request_id = update_response.headers.get("opc-work-request-id")
        return {
            "status": "success",
            "message": f"Boot volume replacement initiated for instance {instance_id} with image {image_id}.",
            "instance_id": instance_id,
            "new_image_id": image_id,
            "work_request_id": work_request_id
        }
    except Exception as e:
        return {"status": "error", "message": f"Error replacing boot volume: {str(e)}"}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
