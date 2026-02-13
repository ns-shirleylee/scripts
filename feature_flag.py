#!/usr/bin/env python3

import logging
import os
import shlex
import subprocess
from typing import List, Optional
import datetime
import json

logger = logging.getLogger(__name__)

# REF: https://docs.google.com/spreadsheets/d/1uc2L1I7rEzCMQJGSkWH0hzO_dSwHUE-24XUJ3k9K47E/edit?gid=0#gid=0
DEPLOYMENT_WINDOW: dict[str, dict[str, str]] = {
    "stork-ruh1-mp-prod-ruh1-nc1": {"start_time": "17:00", "end_time": "01:00"},
    "c4-am2": {"start_time": "19:00", "end_time": "03:00"},
    "stork-zur2-mp-prod-zur2-nc1": {"start_time": "19:00", "end_time": "03:00"},
    "c4-fr4": {"start_time": "19:00", "end_time": "03:00"},
    "stork-fra2-mp-prod-fra2-nc1": {"start_time": "19:00", "end_time": "03:00"},
    "stork-lon3-mp-prod-lon3-nc1": {"start_time": "20:00", "end_time": "04:00"},
    "stork-dfw3-mp-prod-dfw3-nc1": {"start_time": "02:00", "end_time": "10:00"},
    "c4-sjc1": {"start_time": "04:00", "end_time": "12:00"},
    "stork-sjc2-mp-prod-sjc2-nc1": {"start_time": "04:00", "end_time": "12:00"},
    "c1-sv5": {"start_time": "04:00", "end_time": "12:00"},
    "stork-mel2-mp-mel2-nc1": {"start_time": "09:00", "end_time": "17:00"},
    "stork-sin2-mp-prod-sin2-nc1": {"start_time": "12:00", "end_time": "20:00"},
    "stork-bom3-mp-prod-bom3-nc1": {"start_time": "14:30", "end_time": "22:30"},
    "stork-devint-automation-iad0-nc1": {"start_time": "00:00", "end_time": "24:00"},
    "stork-qa01-mp-npe-iad0-nc1": {"start_time": "00:00", "end_time": "24:00"},
    "stork-stg01-mp-iad0-nc4": {"start_time": "00:00", "end_time": "24:00"},
}

# Provisioner URL configuration
VM_API_URL = 'http://provisionervip:6400/client/config'
K8S_API_URL = 'http://provisioner-pycore-provisioner-tm/client/config'


def getProvisionerURL(cluster: str) -> str:
    if "sv5" in cluster or "am2" in cluster or "fr4" in cluster:
        return VM_API_URL
    return K8S_API_URL

CLUSTER: dict[str, List[str]] = {
    "ruh1": ["stork-ruh1-mp-prod-ruh1-nc1"],
    "am2": ["c4-am2"],
    "zur2": ["stork-zur2-mp-prod-zur2-nc1"],
    "fr4": ["c4-fr4"],
    "fra2": ["stork-fra2-mp-prod-fra2-nc1"],
    "lon3": ["stork-lon3-mp-prod-lon3-nc1"],
    "dfw3": ["stork-dfw3-mp-prod-dfw3-nc1"],
    "sjc1": ["c4-sjc1"],
    "sjc2": ["stork-sjc2-mp-prod-sjc2-nc1"],
    "sv5": ["c1-sv5"],
    "mel2": ["stork-mel2-mp-mel2-nc1"],
    "sin2": ["stork-sin2-mp-prod-sin2-nc1"],
    "bom3": ["stork-bom3-mp-prod-bom3-nc1"],
    "devint": ["stork-devint-automation-iad0-nc1"],
    "qa01": ["stork-qa01-mp-npe-iad0-nc1"],
    "stg01": ["stork-stg01-mp-iad0-nc4"],
}


def run_cmd(cmd: str, env: Optional[dict] = None, check: bool = True, capture_output=False) -> subprocess.CompletedProcess:
    """Run a shell command safely.

    Args:
        cmd: Command string to execute.
        env: Optional environment variables to use.
        check: If True, raises CalledProcessError on non-zero exit.

    Returns:
        CompletedProcess instance.
    """
    cmds=shlex.split(cmd)
    logger.debug(cmds)
    return subprocess.run(cmds, env=env, check=check, capture_output=capture_output, text=True)


def select_cluster(cluster: str, value: str|None) -> List[str]:
    """Return list of clusters based on target specifier."""
    cluster = CLUSTER[cluster][0]
    if value is None:
        return cluster
    current_time = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M")
    out_of_window = not (DEPLOYMENT_WINDOW[cluster]["start_time"] <= current_time <= DEPLOYMENT_WINDOW[cluster]["end_time"])
    if out_of_window:
        logger.error(f"Cluster out of deployment window: {cluster}")
        return None

    return cluster

def select_nsk_profile(cluster: str) -> str:
    if "devint" in cluster or "qa01" in cluster or "stg01" in cluster:
        return "nonprod"
    elif cluster in CLUSTER.keys():
        return "prod"
    else:
        raise NotImplementedError()


def confirm(cluster: str, flag: str, value: str, tenant: str) -> bool:
    logger.info("=======================================")
    logger.info(f"* Cluster: {cluster}")
    logger.info(f"* Action: {"read" if value is None else "write"}")
    logger.info(f"* Flag: {flag}")
    if value is not None:
        logger.info(f"* Value: {json.dumps(value)}")
    
    logger.info(f"* Tenant ID: {tenant}")
    logger.info("=======================================")
    try:
        resp = input("Please confirm the information above is correct. And press 'y' to continue... [N/y] ").strip().lower()
    except EOFError:
        return False
    return resp == "y"


def find_webui_namespace_pod(env: Optional[dict]) -> Optional[tuple]:
    """Find namespace and webui pod using kubectl."""
    try:
        result = run_cmd(
            "kubectl get pods -l pod=webui --all-namespaces -o=jsonpath='{.items[0].metadata.namespace},{.items[0].metadata.name}'",
            env=env,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        logger.error("Failed to query kubectl for webui pod: %s", e.stderr)
        raise
    parts = result.stdout.strip().split(',')
    if len(parts) != 2:
        logger.error("Unexpected kubectl output: %s", result.stdout)
        raise
    namespace, pod = parts
    return namespace, pod


def set_flag(cluster: str, namespace: str, pod: str, tenant: str, flag: str, value: str, env: Optional[dict]) -> None:
    import json
    data = {
      flag: value,
      "background": "0",
      "bump_client_config_version": "0"
    }
    cmd = (
          f'''kubectl exec -n {namespace} -t {pod} -- '''
          f'''curl -X POST -H 'Content-type:application/json' -d '{json.dumps(data)}' {getProvisionerURL(cluster)}?tenantid={tenant}'''
        )
    try:
        # cmds=shlex.split(cmd)
        # logger.debug(cmds)
        run_cmd(cmd, env=env)
    except subprocess.CalledProcessError as e:
        logger.error("Failed to execute set_flag()")
        raise

def read_flag(cluster: str, namespace: str, pod: str, tenant: str, flag: str, env: Optional[dict]) -> None:
    try:
        cmd = f'''kubectl exec -n {namespace} -t {pod} -- bash -c "curl {getProvisionerURL(cluster)}?tenantid={tenant} -s | jq | grep '{flag}'"'''
        run_cmd(
            cmd,
            env=env,
        )
    except subprocess.CalledProcessError as e:
        logger.error("Failed to query kubectl for webui pod, or the feature flag is not found: %s", e)
        raise

def process_cluster(cluster: str, tenant: str, flag: str, value: str, run_nsk: bool, nsk_profile: str) -> None:
    env = os.environ.copy()

    if run_nsk:
        try:
            run_cmd(f"nsk cluster kubeconfig --name={cluster} --profile={nsk_profile}", env=env)
        except subprocess.CalledProcessError as e:
            logger.error("nsk failed for cluster %s: %s", cluster, e.stderr)
            raise

    kubeconfig_path = os.path.join(os.path.expanduser("~"), ".nsk", f"{cluster}.yaml")
    env["KUBECONFIG"] = kubeconfig_path

    namespace, pod = find_webui_namespace_pod(env)
    logger.info(f"**** namespace: {namespace}")
    logger.info(f"**** pod: {pod}")

    logger.info(f"**** flag: {flag}")

    if value is None:
        read_flag(cluster, namespace, pod, tenant, flag, env=env)
    else:
        set_flag(cluster, namespace, pod, tenant, flag, value, env=env)

def main() -> None:
    """Entry point"""
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("flag", type=str)
    parser.add_argument("--set", dest="value", type=str, help="Value to set for the flag. If not provided, the script will read the current value of the flag.")
    parser.add_argument("--tenant")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--nsk", action="store_true")
    parser.add_argument("-c", "--cluster", choices=list(CLUSTER.keys()), default="qa01")

    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format='%(asctime)s -%(levelname)s -on line: %(lineno)d -%(message)s')
    logging.debug(args)

    target_cluster = select_cluster(args.cluster, args.value)

    if not target_cluster:
        return

    nsk_profile = select_nsk_profile(args.cluster)

    

    if confirm(target_cluster, args.flag, args.value, args.tenant):
        logger.info(f"** {target_cluster}")
        process_cluster(
            cluster=target_cluster,
            flag=args.flag,
            tenant=args.tenant,
            value=args.value,
            run_nsk=args.nsk,
            nsk_profile=nsk_profile
        )

if __name__ == "__main__":
    main()
