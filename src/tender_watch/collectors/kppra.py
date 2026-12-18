"""Optional Khyber Pakhtunkhwa source. Unverified."""

from tender_watch.collectors.punjab_eproc import PunjabEprocCollector


class KppraCollector(PunjabEprocCollector):
    name = "kppra"
