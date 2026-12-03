from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = [
    ('NP-RTR-001', 'Chennai-Core-Router', 'Router', '10.80.1.1', 'Online', 'Chennai'),
    ('NP-RTR-002', 'Bengaluru-Branch-Router', 'Router', '10.80.1.2', 'Online', 'Bengaluru'),
    ('NP-RTR-003', 'Hyderabad-Edge-Router', 'Router', '10.80.1.3', 'Offline', 'Hyderabad'),
    ('NP-RTR-004', 'Coimbatore-WAN-Router', 'Router', '10.80.1.4', 'Online', 'Coimbatore'),
    ('NP-RTR-005', 'Mumbai-Gateway-Router', 'Router', '10.80.1.5', 'Offline', 'Mumbai'),
    ('NP-SW-001', 'Chennai-Core-Switch', 'Switch', '10.80.2.1', 'Online', 'Chennai'),
    ('NP-SW-002', 'Bengaluru-Floor-Switch', 'Switch', '10.80.2.2', 'Online', 'Bengaluru'),
    ('NP-SW-003', 'Hyderabad-Access-Switch', 'Switch', '10.80.2.3', 'Online', 'Hyderabad'),
    ('NP-SW-004', 'Coimbatore-Lab-Switch', 'Switch', '10.80.2.4', 'Offline', 'Coimbatore'),
    ('NP-SW-005', 'Mumbai-Edge-Switch', 'Switch', '10.80.2.5', 'Online', 'Mumbai'),
    ('NP-SRV-001', 'Chennai-App-Server', 'Server', '10.80.3.1', 'Online', 'Chennai'),
    ('NP-SRV-002', 'Bengaluru-File-Server', 'Server', '10.80.3.2', 'Online', 'Bengaluru'),
    ('NP-SRV-003', 'Hyderabad-Web-Server', 'Server', '10.80.3.3', 'Online', 'Hyderabad'),
    ('NP-SRV-004', 'Coimbatore-Backup-Server', 'Server', '10.80.3.4', 'Offline', 'Coimbatore'),
    ('NP-SRV-005', 'Mumbai-Monitoring-Server', 'Server', '10.80.3.5', 'Online', 'Mumbai'),
]


class Command(BaseCommand):
    help = 'Create the Hands-on 8 demo devices without changing existing records.'

    def handle(self, *args, **options):
        created_count = 0
        for device_id, name, device_type, ip_address, status, location in DEVICES:
            _, created = Device.objects.get_or_create(device_id=device_id, defaults={
                'device_name': name, 'device_type': device_type, 'ip_address': ip_address,
                'status': status, 'location': location,
            })
            created_count += int(created)
        self.stdout.write(f'Created: {created_count}; existing: {len(DEVICES) - created_count}; current total: {Device.objects.count()}')