#!/bin/bash
# Run in Oracle Cloud Shell (browser terminal, already logged in):
#   curl -fsSL https://raw.githubusercontent.com/withaphelion-afk/Aphelion/main/infra/oracle/create.sh | bash
# Creates ONLY Always Free resources: network, 1 ARM server (4 OCPU / 24 GB / 100 GB disk), and a 1-unit
# budget alert. Safe to re-run: reuses what exists. Hard limits are checked before anything is created.
set -euo pipefail
OCPUS=${OCPUS:-4}; MEM=${MEM:-24}; DISK=${DISK:-100}; EMAIL="${ALERT_EMAIL:-sakshamgagneja2015@gmail.com}"
[ $OCPUS -le 4 ] && [ $MEM -le 24 ] && [ $DISK -le 200 ] || { echo "REFUSED: outside Always Free"; exit 1; }
if [ "${SIZE:-arm}" = micro ]; then SHAPE=VM.Standard.E2.1.Micro; SC=""; DISK=50; NAME=aphelion-micro
else SHAPE=VM.Standard.A1.Flex; SC="--shape-config {\"ocpus\":$OCPUS,\"memoryInGBs\":$MEM}"; NAME=aphelion; fi
C="${OCI_TENANCY:-ocid1.tenancy.oc1..aaaaaaaa5cekvfzfy7he54svrxhgiomurdjwnrga4a4xwasr5m6ssw2kwnpq}"
q(){ oci "$@" --raw-output 2>/dev/null; }
echo "▶ network"
V=$(q network vcn list -c "$C" --display-name aphelion-vcn --query 'data[0].id')
if [ -z "$V" ] || [ "$V" = "null" ]; then
  V=$(q network vcn create -c "$C" --cidr-blocks '["10.0.0.0/16"]' --display-name aphelion-vcn --dns-label aphvcn --wait-for-state AVAILABLE --query data.id)
  IGW=$(q network internet-gateway create -c "$C" --vcn-id "$V" --is-enabled true --display-name aphelion-igw --wait-for-state AVAILABLE --query data.id)
  RT=$(q network vcn get --vcn-id "$V" --query 'data."default-route-table-id"')
  oci network route-table update --rt-id "$RT" --force --route-rules "[{\"destination\":\"0.0.0.0/0\",\"destinationType\":\"CIDR_BLOCK\",\"networkEntityId\":\"$IGW\"}]" >/dev/null
  SL=$(q network vcn get --vcn-id "$V" --query 'data."default-security-list-id"')
  R(){ echo "{\"source\":\"0.0.0.0/0\",\"protocol\":\"6\",\"tcpOptions\":{\"destinationPortRange\":{\"min\":$1,\"max\":$1}}}"; }
  oci network security-list update --security-list-id "$SL" --force \
    --ingress-security-rules "[$(R 22),$(R 80),$(R 443)]" --egress-security-rules '[{"destination":"0.0.0.0/0","protocol":"all"}]' >/dev/null
  oci network subnet create -c "$C" --vcn-id "$V" --cidr-block 10.0.0.0/24 --display-name aphelion-subnet --dns-label aphsub --wait-for-state AVAILABLE >/dev/null
fi
SUB=$(q network subnet list -c "$C" --vcn-id "$V" --display-name aphelion-subnet --query 'data[0].id')
echo "▶ image"
IMG=$(q compute image list -c "$C" --operating-system "Canonical Ubuntu" --operating-system-version "24.04" --shape $SHAPE --sort-by TIMECREATED --query 'data[0].id')
[ -f ~/aphelion_key ] || ssh-keygen -t rsa -b 4096 -m PEM -f ~/aphelion_key -N "" -q || { echo "could not create SSH key"; exit 1; }
curl -fsSL https://raw.githubusercontent.com/withaphelion-afk/Aphelion/main/infra/oracle/cloud-init.sh -o ~/cloud-init.sh
I=$(q compute instance list -c "$C" --display-name $NAME --lifecycle-state RUNNING --query 'data[0].id')
if [ -z "$I" ] || [ "$I" = "null" ]; then
  echo "▶ server ($SHAPE; retries if Mumbai is out of capacity)"
  for try in $(seq 1 ${TRIES:-180}); do
    for AD in $(oci iam availability-domain list -c "$C" --query 'data[].name' --raw-output | tr -d '[]", '); do
      if I=$(oci compute instance launch -c "$C" --availability-domain "$AD" --shape $SHAPE \
          $SC --image-id "$IMG" --subnet-id "$SUB" --assign-public-ip true \
          --display-name $NAME --ssh-authorized-keys-file ~/aphelion_key.pub --user-data-file ~/cloud-init.sh \
          --boot-volume-size-in-gbs $DISK --wait-for-state RUNNING --query data.id --raw-output 2>/tmp/launch.err); then break 2; fi
      grep -qiE "capacity|TooManyRequests|\"status\": 429" /tmp/launch.err || { cat /tmp/launch.err; exit 1; }
      sleep 5
    done
    W=$(( 90 + RANDOM % 60 )); echo "  $(date +%H:%M) no capacity yet (or rate-limited), retry $try/${TRIES:-180} in ${W}s"; sleep $W
  done
  [ -n "$I" ] && [ "${I#ocid1.instance}" != "$I" ] || { echo "Still no ARM capacity. Re-run later, or smaller: OCPUS=2 MEM=12 bash create.sh"; exit 1; }
fi
IP=$(q compute instance list-vnics --instance-id "$I" --query 'data[0]."public-ip"')
echo "▶ budget alert (emails you if any cost ever appears)"
B=$(q budgets budget list -c "$C" --query 'data[?"display-name"==`aphelion-zero-cost`].id | [0]')
if [ -z "$B" ] || [ "$B" = "null" ]; then
  B=$(q budgets budget create -c "$C" --amount 1 --reset-period MONTHLY --target-type COMPARTMENT --targets "[\"$C\"]" --display-name aphelion-zero-cost --query data.id)
  oci budgets alert-rule create --budget-id "$B" --type ACTUAL --threshold 1 --threshold-type PERCENTAGE --recipients "$EMAIL" --display-name any-cost >/dev/null
fi
echo
echo "✅ DONE. Public IP: $IP   (website will be https://${IP//./-}.sslip.io after the first deploy)"
echo "   SSH key: Cloud Shell menu → Download → file: aphelion_key   (keep it private)"
