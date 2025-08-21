OCI Compute DevOps via Slack

This repository enables managing OCI Compute instances directly from Slack chat.
It simplifies DevOps workflows by allowing natural language commands for common compute operations.

What it Does

Start, stop, reboot, or check status of OCI compute instances

Perform routine operational tasks from Slack

Extendable to custom workflows like patching, scaling, or tagging

How it Works

Slack – User sends a command in natural language

MCP Server – Interprets and routes the request

OCI AI Agent – Maps natural language into OCI API actions

OCI SDK/API – Executes the action on OCI Compute

Slack  --->  MCP Server  --->  OCI AI Agent  --->  OCI Compute API

Example Usage

In Slack, you can type:

start compute instance webserver01
stop compute instance test-vm
Create new compute VM
Create New Block Volume
Attach New Block Volume with existing instance
Replance Compute Image
status of compute Instance
Resize Compute VM
Attach Secondary Nic

The bot responds with the result after performing the action in OCI.

Extensibility

Add support for other OCI services

Train the AI Agent with new skills

Integrate with CI/CD or monitoring tools for end-to-end automation
