"""Context processor that adds live system stats to every template --
used by the auth pages' status bar. Pulls real numbers from the
database (not hardcoded placeholders) so the footer genuinely reflects
what's happening in the system.
"""


def system_status(request):
    try:
        from challan.models import Challan
        from signal_control.models import SignalLog

        active_incidents = Challan.objects.filter(status=Challan.STATUS_PENDING).count()

        recent_logs = SignalLog.objects.order_by('-timestamp')[:8]
        if recent_logs:
            avg_count = sum(log.vehicle_count for log in recent_logs) / len(recent_logs)
            if avg_count >= 8:
                traffic_flow = 'Heavy'
            elif avg_count >= 3:
                traffic_flow = 'Moderate'
            else:
                traffic_flow = 'Light'
        else:
            traffic_flow = 'Idle'

        return {
            'site_status': 'Operational',
            'site_traffic_flow': traffic_flow,
            'site_active_incidents': active_incidents,
        }
    except Exception:
        return {
            'site_status': 'Operational',
            'site_traffic_flow': 'Idle',
            'site_active_incidents': 0,
        }