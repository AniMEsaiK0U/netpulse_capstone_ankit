from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Device


class DeviceModelAdminTests(TestCase):
	def setUp(self):
		self.device = Device.objects.create(
			device_id='RTR-001', device_name='Branch Router', device_type=Device.DeviceType.ROUTER,
			ip_address='10.0.0.1', location='Chennai',
		)

	def test_default_and_string_representation(self):
		self.assertEqual(self.device.status, Device.Status.ONLINE)
		self.assertEqual(str(self.device), 'RTR-001 - Branch Router')
		self.assertIsNotNone(self.device.created_at)

	def test_device_id_is_unique(self):
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(device_id='RTR-001', device_name='Duplicate', device_type='Server',
								  ip_address='10.0.0.2', location='Mumbai')

	def test_admin_registration_and_configuration(self):
		model_admin = admin.site._registry[Device]
		self.assertEqual(model_admin.search_fields, ('device_id', 'device_name', 'ip_address'))
		self.assertEqual(model_admin.list_filter, ('device_type', 'status'))
		self.assertEqual(model_admin.ordering, ('device_id',))

	def test_admin_pages_are_available_to_staff(self):
		user = get_user_model().objects.create(username='test-admin', is_staff=True, is_superuser=True)
		user.set_unusable_password()
		user.save()
		self.client.force_login(user)
		self.assertEqual(self.client.get(reverse('admin:devices_device_changelist')).status_code, 200)
		self.assertEqual(self.client.get(reverse('admin:devices_device_add')).status_code, 200)

	def test_admin_search_filter_and_add(self):
		user = get_user_model().objects.create(username='test-admin', is_staff=True, is_superuser=True)
		self.client.force_login(user)
		url = reverse('admin:devices_device_changelist')
		self.assertContains(self.client.get(url, {'q': 'RTR-001', 'status__exact': 'Online'}), 'Branch Router')
		self.assertNotContains(self.client.get(url, {'device_type__exact': 'Server'}), 'Branch Router')
		response = self.client.post(reverse('admin:devices_device_add'), {
			'device_id': 'SRV-002', 'device_name': 'Test Server', 'device_type': 'Server',
			'ip_address': '10.0.0.9', 'status': 'Online', 'location': 'Mumbai', '_save': 'Save',
		})
		self.assertEqual(response.status_code, 302)
		self.assertTrue(Device.objects.filter(device_id='SRV-002').exists())


class DashboardTests(TestCase):
	def setUp(self):
		Device.objects.create(device_id='RTR-001', device_name='Branch Router', device_type='Router',
							  ip_address='10.1.1.1', status='Online', location='Chennai')
		Device.objects.create(device_id='SW-001', device_name='Floor Switch', device_type='Switch',
							  ip_address='10.1.1.2', status='Offline', location='Mumbai')

	def test_dashboard_counts_and_inventory(self):
		response = self.client.get(reverse('devices:dashboard'))
		self.assertEqual(response.status_code, 200)
		self.assertEqual([response.context[key] for key in ('total', 'online', 'offline', 'locations')], [2, 1, 1, 2])
		self.assertContains(response, 'Branch Router')
		self.assertContains(response, reverse('admin:devices_device_add'))

	def test_search_fields_and_combined_filters(self):
		for search in ('branch', 'RTR-001', '10.1.1.1', 'chennai'):
			response = self.client.get(reverse('devices:device_list'), {'search': search})
			self.assertContains(response, 'Branch Router')
			self.assertNotContains(response, 'Floor Switch')
		response = self.client.get(reverse('devices:device_list'), {'status': 'Offline', 'device_type': 'Switch'})
		self.assertContains(response, 'Floor Switch')
		self.assertNotContains(response, 'Branch Router')
		self.assertEqual(response.context['selected_status'], 'Offline')

	def test_empty_inventory(self):
		Device.objects.all().delete()
		response = self.client.get(reverse('devices:dashboard'))
		self.assertContains(response, 'No devices match your filters.')
		self.assertEqual([response.context[key] for key in ('total', 'online', 'offline', 'locations')], [0, 0, 0, 0])


class SeedDevicesTests(TestCase):
	def test_seed_counts_and_repeatability(self):
		first = StringIO()
		second = StringIO()
		call_command('seed_devices', stdout=first)
		call_command('seed_devices', stdout=second)
		self.assertIn('Created: 15; existing: 0; current total: 15', first.getvalue())
		self.assertIn('Created: 0; existing: 15; current total: 15', second.getvalue())
		self.assertEqual(Device.objects.filter(status='Online').count(), 11)
		self.assertEqual(Device.objects.filter(status='Offline').count(), 4)
		self.assertEqual(Device.objects.values('location').distinct().count(), 5)
		for device_type in Device.DeviceType.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)

	def test_existing_record_is_not_overwritten(self):
		existing = Device.objects.create(device_id='NP-RTR-001', device_name='Learner Device',
										 device_type='Server', ip_address='10.1.1.9', location='Other')
		output = StringIO()
		call_command('seed_devices', stdout=output)
		existing.refresh_from_db()
		self.assertEqual(existing.device_name, 'Learner Device')
		self.assertEqual(existing.device_type, 'Server')
		self.assertIn('Created: 14; existing: 1; current total: 15', output.getvalue())
