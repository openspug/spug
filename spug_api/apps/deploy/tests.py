# Copyright: (c) OpenSpug Organization. https://github.com/openspug/spug
# Released under the AGPL-3.0 License.
from socket import timeout
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from libs.ssh import SSH


class SSHStreamTests(SimpleTestCase):
    def make_stream(self, *chunks):
        ssh = SSH('unused')
        channel = Mock()
        channel.recv.side_effect = [*chunks, timeout()]
        channel.recv_ready.return_value = False
        with patch.object(ssh, '_get_channel', return_value=channel), patch.object(ssh, 'put_file_by_fl'):
            yield from ssh.exec_command_with_stream('printf message')

    def test_unsplit_exit_marker(self):
        stream = self.make_stream(b'messageSpug EOF 2108111926 17\r\n')
        self.assertEqual(list(stream), [(17, 'message')])

    def test_no_output(self):
        stream = self.make_stream(b'Spug EOF 2108111926 0\r\n')
        self.assertEqual(list(stream), [(0, '')])

    def test_exit_marker_split_across_reads(self):
        stream = self.make_stream(b'messageSpug EO', b'F 2108111926 0\r', b'\n')
        self.assertEqual(next(stream), (-1, 'message'))
        self.assertEqual(list(stream), [(0, '')])

    def test_status_digits_split_across_reads(self):
        stream = self.make_stream(b'Spug EOF 2108111926 1', b'7\n')
        self.assertEqual(list(stream), [(17, '')])

    def test_partial_marker_that_is_normal_output(self):
        stream = self.make_stream(b'oneSpug E', b'XtwoSpug EOF 2108111926 0\n')
        self.assertEqual(next(stream), (-1, 'one'))
        self.assertEqual(list(stream), [(0, 'Spug EXtwo')])

    def test_split_output_character(self):
        char = '中'.encode()
        stream = self.make_stream(char[:1], char[1:] + b'Spug EOF 2108111926 0\n')
        self.assertEqual(list(stream), [(0, '中')])

    def test_echoed_marker_is_normal_output(self):
        stream = self.make_stream(b'echo ', b'Spug EOF 2108111926 9\r\nSpug EOF 2108111926 0\n')
        self.assertEqual(list(stream), [(-1, 'echo '), (0, 'Spug EOF 2108111926 9\r\n')])

    def test_partial_marker_at_channel_close(self):
        stream = self.make_stream(b'oneSpug E', b'')
        self.assertEqual(list(stream), [(-1, 'one'), (-1, 'Spug E')])

    def test_timeout_still_propagates_after_output(self):
        stream = self.make_stream(b'progress')
        self.assertEqual(next(stream), (-1, 'progress'))
        with self.assertRaises(timeout):
            next(stream)
