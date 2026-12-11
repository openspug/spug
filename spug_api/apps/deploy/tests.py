# Copyright: (c) OpenSpug Organization. https://github.com/openspug/spug
# Released under the AGPL-3.0 License.
from types import SimpleNamespace
from unittest.mock import patch
import json

from django.test import SimpleTestCase

from apps.deploy.helper import Helper


class DeployNotificationTests(SimpleTestCase):
    def make_request(self, config):
        return SimpleNamespace(deploy=SimpleNamespace(rst_notify=json.dumps(config)),
                               host_ids='[]', version='1.0')

    def test_skip_notification_without_enabled_mode(self):
        configs = ({}, {'value': 'https://example.com'}, {'mode': '', 'value': 'https://example.com'},
                   {'mode': '0', 'value': 'https://example.com'})
        with patch('apps.deploy.helper.Host.objects.filter') as host_filter:
            for config in configs:
                with self.subTest(config=config):
                    Helper.send_deploy_notify(self.make_request(config))
        host_filter.assert_not_called()

    def test_send_notification_with_configured_mode(self):
        url = 'https://example.com'
        req = self.make_request({'mode': '1', 'value': url})
        with patch('apps.deploy.helper.Host.objects.filter', return_value=[]), \
                patch.object(Helper, '_make_dd_notify') as notify:
            Helper.send_deploy_notify(req, 'approve_req')
        notify.assert_called_once_with(url, 'approve_req', req, '1.0', '')
