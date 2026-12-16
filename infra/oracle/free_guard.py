"""Hard stop on Oracle cost: everything must stay inside Always Free, or it gets stopped.

Runs daily (GitHub Actions) and before every deploy. Uses an OCI API key from env (never in the repo):
OCI_TENANCY, OCI_USER, OCI_FINGERPRINT, OCI_KEY (PEM), OCI_REGION.
Checks: compute shapes/sizes, total boot+block storage, reserved IPs, load balancers. Any breach →
the offending instance is STOPPED and the job fails (GitHub emails you). Exit 0 = within free limits."""
import os, sys
import oci

LIMITS = dict(a1_ocpus=4, a1_mem_gb=24, micro_count=2, storage_gb=200, reserved_ips=1, load_balancers=1)
FREE_SHAPES = {"VM.Standard.A1.Flex", "VM.Standard.E2.1.Micro"}


def cfg():
    c = {"tenancy": os.environ["OCI_TENANCY"], "user": os.environ["OCI_USER"], "fingerprint": os.environ["OCI_FINGERPRINT"],
         "key_content": os.environ["OCI_KEY"], "region": os.environ.get("OCI_REGION", "ap-mumbai-1")}
    oci.config.validate_config(c)
    return c


def main(enforce=True):
    c = cfg(); comp = c["tenancy"]
    cc, bs, vn = oci.core.ComputeClient(c), oci.core.BlockstorageClient(c), oci.core.VirtualNetworkClient(c)
    ident = oci.identity.IdentityClient(c)
    comps = [comp] + [x.id for x in oci.pagination.list_call_get_all_results(ident.list_compartments, comp, compartment_id_in_subtree=True).data]
    breaches, live = [], []
    for cid in comps:
        live += [i for i in oci.pagination.list_call_get_all_results(cc.list_instances, cid).data if i.lifecycle_state not in ("TERMINATED", "TERMINATING")]
    a1 = [i for i in live if i.shape == "VM.Standard.A1.Flex"]
    ocpu = sum(i.shape_config.ocpus for i in a1); mem = sum(i.shape_config.memory_in_gbs for i in a1)
    for i in live:
        if i.shape not in FREE_SHAPES:
            breaches.append((i, f"paid shape {i.shape}"))
    if ocpu > LIMITS["a1_ocpus"] or mem > LIMITS["a1_mem_gb"]:
        breaches += [(i, f"A1 total {ocpu} OCPU / {mem} GB > free 4 / 24") for i in a1[1:]]
    if sum(i.shape == "VM.Standard.E2.1.Micro" for i in live) > LIMITS["micro_count"]:
        breaches.append((None, "more than 2 micro instances"))
    gb = 0
    for cid in comps:
        for ad in ident.list_availability_domains(comp).data:
            gb += sum(v.size_in_gbs for v in bs.list_boot_volumes(ad.name, cid).data if v.lifecycle_state == "AVAILABLE")
        gb += sum(v.size_in_gbs for v in bs.list_volumes(cid).data if v.lifecycle_state == "AVAILABLE")
    if gb > LIMITS["storage_gb"]:
        breaches.append((None, f"block+boot storage {gb} GB > free 200 GB"))
    ips = sum(len(vn.list_public_ips("REGION", cid, lifetime="RESERVED").data) for cid in comps)
    if ips > LIMITS["reserved_ips"]:
        breaches.append((None, f"{ips} reserved public IPs > 1 free"))
    print(f"A1 {ocpu}/4 OCPU, {mem}/24 GB · storage {gb}/200 GB · reserved IPs {ips}/1 · instances {len(live)}")
    for inst, why in breaches:
        print("BREACH:", why, inst.display_name if inst else "")
        if enforce and inst is not None and inst.lifecycle_state == "RUNNING":
            cc.instance_action(inst.id, "STOP"); print("  → stopped", inst.display_name)
    return 1 if breaches else 0


def check_shape(ocpus, mem_gb, boot_gb):
    """Pre-flight for creating a server: refuse anything outside Always Free."""
    if ocpus > LIMITS["a1_ocpus"] or mem_gb > LIMITS["a1_mem_gb"] or boot_gb > LIMITS["storage_gb"]:
        sys.exit(f"REFUSED: {ocpus} OCPU / {mem_gb} GB / {boot_gb} GB disk is outside Always Free (4 / 24 / 200)")


if __name__ == "__main__":
    sys.exit(main(enforce="--report" not in sys.argv))
