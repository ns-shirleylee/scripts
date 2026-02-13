#!/usr/bin/env python3

import logging
import os
import shlex
import subprocess
from typing import List, Optional
import datetime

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
    "eu": [
        "stork-ruh1-mp-prod-ruh1-nc1",
        "c4-am2",
        "stork-zur2-mp-prod-zur2-nc1",
        "c4-fr4",
        "stork-fra2-mp-prod-fra2-nc1",
        "stork-lon3-mp-prod-lon3-nc1",
    ],
    "us": [
        "stork-dfw3-mp-prod-dfw3-nc1",
        "c4-sjc1",
        "stork-sjc2-mp-prod-sjc2-nc1",
        "c1-sv5",
    ],
    "asia": [
        "stork-mel2-mp-mel2-nc1",
        "stork-sin2-mp-prod-sin2-nc1",
        "stork-bom3-mp-prod-bom3-nc1",
    ],
    "prod": [
        "stork-ruh1-mp-prod-ruh1-nc1",
        "c4-am2",
        "stork-zur2-mp-prod-zur2-nc1",
        "c4-fr4",
        "stork-fra2-mp-prod-fra2-nc1",
        "stork-lon3-mp-prod-lon3-nc1",
        "stork-dfw3-mp-prod-dfw3-nc1",
        "c4-sjc1",
        "stork-sjc2-mp-prod-sjc2-nc1",
        "c1-sv5",
        "stork-mel2-mp-mel2-nc1",
        "stork-sin2-mp-prod-sin2-nc1",
        "stork-bom3-mp-prod-bom3-nc1",
    ],
    "npe": [
        "stork-devint-automation-iad0-nc1",
        "stork-qa01-mp-npe-iad0-nc1",
        "stork-stg01-mp-iad0-nc4",
    ],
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


def select_clusters(target: str, action: str) -> List[str]:
    """Return list of clusters based on target specifier."""
    clusters = CLUSTER[target]
    if action == 'read':
        return clusters
    current_time = datetime.datetime.now(datetime.timezone.utc).strftime("%H:%M")
    out_of_window_clusters = [
        cluster for cluster in clusters
        if not (DEPLOYMENT_WINDOW[cluster]["start_time"] <= current_time <= DEPLOYMENT_WINDOW[cluster]["end_time"])
    ]
    if len(out_of_window_clusters) > 0:
        logger.error(f"Clusters out of deployment window: {out_of_window_clusters}")
        return []

    return clusters

def select_nsk_profile(target: str) -> str:
    if target == "npe" or target in CLUSTER["npe"]:
        return "nonprod"
    elif target in CLUSTER.keys():
        return "prod"
    else:
        raise NotImplementedError()


def confirm(target_clusters: List[str], flags: List[str], action: str) -> bool:
    logger.info("=======================================")
    logger.info(f"* Clusters: {', '.join(target_clusters)}")
    logger.info(f"* Action: {action}")
    logger.info(f"* Flag: {', '.join(flags)}")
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


def set_flag(namespace: str, pod: str, flag: str, enable: bool, env: Optional[dict]) -> None:
    cmd = f"kubectl exec -n {namespace} -t {pod} -- php /opt/ns/bin/ws_scripts/controlFlags.php -n {flag} -e {'1' if enable else '0'}"
    try:
        run_cmd(cmd, env=env)
    except subprocess.CalledProcessError as e:
        logger.error("Failed to execute set_flag()")
        raise

def read_flag(namespace: str, pod: str, flag: str, env: Optional[dict]) -> None:
    try:
        cmd = f'''kubectl exec -n {namespace} {pod} -- bash -c "read HOST PORT USER PASSWORD <<< $(jq -r '.host, .port, .user, .password' /opt/ns/common/remote/mysql | tr '\n' ' '); mysql -h $HOST -P $PORT -u $USER -p$PASSWORD -e \\"select * from core_data.ws_control_flags where name='{flag}'\\""'''
        run_cmd(
            cmd,
            env=env,
        )
    except subprocess.CalledProcessError as e:
        logger.error("Failed to query kubectl for webui pod: %s", e.stderr)
        raise

def process_cluster(cluster: str, flags: List[str], action: str, run_nsk: bool, nsk_profile: str) -> None:
    logger.info(f"process_cluster: {cluster}")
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

    for flag in flags:
        logger.info(f"**** {flag}")
        if action == "read":
            read_flag(namespace, pod, flag, env=env)
        else:
            set_flag(namespace, pod, flag, enable=(action=="enable"), env=env)

def main() -> None:
    """Entry point"""
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("flags", action="extend", nargs="+", type=str)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--on", "--enable", help="Enable the control flag.", action="store_const", dest="action", const="enable")
    group.add_argument("--off", "--disable", help="Disable the control flag.", action="store_const", dest="action", const="disable")
    group.add_argument("--read", help="Read the current control flag value.", action="store_const", dest="action", const="read")
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--nsk", action="store_true")
    parser.add_argument("-c", "--cluster", choices=list(CLUSTER.keys()), default="qa01")

    args = parser.parse_args()

    target_clusters = select_clusters(args.cluster, args.action)

    if len(target_clusters) == 0:
        return

    nsk_profile = select_nsk_profile(args.cluster)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format='%(asctime)s -%(levelname)s -on line: %(lineno)d -%(message)s')

    if confirm(target_clusters, args.flags, args.action):
        for cluster in target_clusters:
            logger.info(f"** {cluster}")
            process_cluster(
                cluster=cluster,
                flags=args.flags,
                action=args.action,
                run_nsk=args.nsk,
                nsk_profile=nsk_profile
            )

if __name__ == "__main__":
    main()
