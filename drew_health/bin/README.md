Scripts for the app's lookup commands live here.

`drew_status_lookup.py` is an external lookup wired as `drew_status` in transforms.conf.
It can call Drew's API for live thresholds and row status, but ships **disabled**
(`drew_status.conf` → `enabled = false`) and always fails open (empty status, exit 0).
No endpoint or secret is hardcoded; the token is read from Splunk `storage/passwords`
only when enabled. Keep it off for Splunk Cloud AppInspect until outbound review is ready.
