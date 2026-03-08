"""
SSH collector service — reads Docker stats from remote servers via Paramiko.
Connects via ssh-agent (passphrase-free) or stored key file.
"""
import io
import re
import os
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


def decrypt_key(encrypted_key: str) -> str:
    fernet_key = os.getenv("ENCRYPTION_KEY", "")
    if not fernet_key:
        return encrypted_key
    try:
        from cryptography.fernet import Fernet
        f = Fernet(fernet_key.encode())
        return f.decrypt(encrypted_key.encode()).decode()
    except Exception:
        return encrypted_key


def encrypt_key(plain_key: str) -> str:
    fernet_key = os.getenv("ENCRYPTION_KEY", "")
    if not fernet_key:
        return plain_key
    try:
        from cryptography.fernet import Fernet
        f = Fernet(fernet_key.encode())
        return f.encrypt(plain_key.encode()).decode()
    except Exception:
        return plain_key


def _make_ssh_client(server) -> "paramiko.SSHClient":
    """
    Build a connected Paramiko SSHClient.
    Strategy (in order):
      1. ssh-agent  — uses whatever keys the agent has unlocked (handles passphrase-protected keys)
      2. Key file   — uses the key stored in DB (works for passphrase-free keys)
      3. look_for_keys=True — let Paramiko scan ~/.ssh automatically
    """
    import paramiko

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    base = {
        "hostname": server.ssh_host,
        "port": server.ssh_port,
        "username": server.ssh_username,
        "timeout": 30,
    }

    # ── Strategy 1: ssh-agent ────────────────────────────────────────────────
    agent = paramiko.Agent()
    agent_keys = agent.get_keys()
    if agent_keys:
        logger.info(f"ssh-agent has {len(agent_keys)} key(s) — trying agent auth")
        for ak in agent_keys:
            try:
                client.connect(**base, pkey=ak, allow_agent=False, look_for_keys=False)
                logger.info("Connected via ssh-agent key")
                return client
            except paramiko.AuthenticationException:
                continue
            except Exception as e:
                logger.debug(f"Agent key attempt failed: {e}")
                continue

    # ── Strategy 2: key file from DB ────────────────────────────────────────
    if server.ssh_private_key_encrypted:
        key_text = decrypt_key(server.ssh_private_key_encrypted)
        key_file = io.StringIO(key_text)
        for KeyClass in (paramiko.Ed25519Key, paramiko.RSAKey, paramiko.ECDSAKey):
            try:
                key_file.seek(0)
                pkey = KeyClass.from_private_key(key_file)
                client.connect(**base, pkey=pkey, allow_agent=False, look_for_keys=False)
                logger.info(f"Connected via {KeyClass.__name__} from DB")
                return client
            except (paramiko.SSHException, paramiko.AuthenticationException):
                continue
            except Exception as e:
                logger.debug(f"{KeyClass.__name__} attempt failed: {e}")
                continue

    # ── Strategy 3: let Paramiko find keys in ~/.ssh ─────────────────────────
    client.connect(**base, allow_agent=True, look_for_keys=True)
    logger.info("Connected via ~/.ssh key discovery")
    return client


def _parse_docker_stats(output: str) -> list[dict]:
    results = []
    lines = output.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line or line.startswith("NAME") or line.startswith("CONTAINER"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 4:
            continue
        try:
            name = parts[0]
            cpu_str = parts[1].replace("%", "").strip()
            cpu_percent = float(cpu_str) if cpu_str and cpu_str != "--" else 0.0

            mem_str = parts[2]
            mem_mb = 0.0
            mem_match = re.match(r"([\d.]+)\s*(MiB|GiB|MB|GB|kB|KiB)", mem_str)
            if mem_match:
                val = float(mem_match.group(1))
                unit = mem_match.group(2)
                if unit in ("GiB", "GB"):
                    mem_mb = val * 1024
                elif unit in ("kB", "KiB"):
                    mem_mb = val / 1024
                else:
                    mem_mb = val

            net_str = parts[3]
            net_mb = 0.0
            for np in net_str.split("/"):
                np = np.strip()
                net_match = re.match(r"([\d.]+)\s*(MB|MiB|GB|GiB|kB|KB|B)", np)
                if net_match:
                    val = float(net_match.group(1))
                    unit = net_match.group(2)
                    if unit in ("GB", "GiB"):
                        net_mb += val * 1024
                    elif unit in ("kB", "KB"):
                        net_mb += val / 1024
                    elif unit == "B":
                        net_mb += val / (1024 * 1024)
                    else:
                        net_mb += val

            results.append({
                "name": name,
                "cpu_percent": cpu_percent,
                "memory_mb": mem_mb,
                "network_io_mb": net_mb,
            })
        except (ValueError, IndexError) as e:
            logger.warning(f"Could not parse docker stats line: {line!r} — {e}")
    return results


def test_ssh_connection(server) -> dict:
    try:
        import paramiko
    except ImportError:
        return {"success": False, "message": "paramiko not installed"}
    try:
        client = _make_ssh_client(server)
        _, stdout, _ = client.exec_command("echo ecotrace-ok")
        result = stdout.read().decode().strip()
        client.close()
        if "ecotrace-ok" in result:
            return {"success": True, "message": "Connection successful"}
        return {"success": False, "message": f"Unexpected response: {result}"}
    except Exception as e:
        return {"success": False, "message": str(e)}


def collect_docker_metrics(db, server) -> int:
    try:
        import paramiko
    except ImportError:
        logger.error("paramiko not installed")
        return 0

    from models import Project, DockerMetricRecord
    from services.carbon_calculator import calculate_infrastructure_co2

    try:
        client = _make_ssh_client(server)

        cmd = 'docker stats --no-stream --format "table {{.Name}},{{.CPUPerc}},{{.MemUsage}},{{.NetIO}}"'
        _, stdout, _ = client.exec_command(cmd)
        output = stdout.read().decode()
        client.close()

        logger.info(f"docker stats output:\n{output}")

        if not output.strip():
            logger.warning(f"Empty docker stats output from {server.nickname}")
            return 0

        stats = _parse_docker_stats(output)
        logger.info(f"Parsed {len(stats)} container stat(s): {[s['name'] for s in stats]}")

        projects = db.query(Project).filter(Project.server_id == server.id).all()
        container_project_map: dict[str, Project] = {}
        for proj in projects:
            if proj.container_names:
                for cname in proj.container_names.split(","):
                    cname = cname.strip()
                    if cname:
                        container_project_map[cname] = proj

        logger.info(f"Container→project map: {list(container_project_map.keys())}")

        records_created = 0
        now = datetime.utcnow()

        # Compute elapsed hours since last poll — this is the real measurement window.
        # Cap at 24h to avoid absurd values on first poll or long gaps.
        if server.last_polled_at:
            elapsed_seconds = (now - server.last_polled_at).total_seconds()
            duration_hours = min(max(elapsed_seconds / 3600.0, 0.01), 24.0)
        else:
            duration_hours = 1.0  # first-ever poll: assume 1h window

        logger.info(f"Poll interval: {duration_hours:.3f}h since last poll at {server.last_polled_at}")

        for stat in stats:
            matched_project = None
            for cname, proj in container_project_map.items():
                if cname in stat["name"] or stat["name"] in cname:
                    matched_project = proj
                    break

            if matched_project is None:
                logger.debug(f"No project match for container: {stat['name']}")
                continue

            co2 = calculate_infrastructure_co2(
                cpu_percent=stat["cpu_percent"],
                instance_type=server.instance_type,
                region=server.cloud_region,
                duration_hours=duration_hours,
            )

            record = DockerMetricRecord(
                project_id=matched_project.id,
                collected_at=now,
                container_name=stat["name"],
                cpu_percent=stat["cpu_percent"],
                memory_mb=stat["memory_mb"],
                network_io_mb=stat["network_io_mb"],
                duration_hours=duration_hours,
                co2_kg=co2,
            )
            db.add(record)
            records_created += 1
            logger.info(f"Recorded {stat['name']}: CPU={stat['cpu_percent']}% CO2={co2:.6f}kg")

        server.last_polled_at = now
        db.commit()
        logger.info(f"Committed {records_created} records from {server.nickname}")
        return records_created

    except Exception as e:
        logger.error(f"Failed to collect Docker metrics from {server.nickname}: {e}", exc_info=True)
        db.rollback()
        return 0


def collect_all_servers(db) -> None:
    from models import Server
    for server in db.query(Server).all():
        logger.info(f"Collecting metrics from: {server.nickname}")
        count = collect_docker_metrics(db, server)
        logger.info(f"Created {count} records from {server.nickname}")
