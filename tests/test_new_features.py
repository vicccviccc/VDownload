import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from storage import LocalStore, filter_history, history_stats
from downloader import video_metadata
from dependencies import tool_version


class NewFeaturesTests(unittest.TestCase):
    def test_metadata(self):
        result = video_metadata({'title': 'Teste', 'uploader': 'Canal', 'duration': 3661})
        self.assertEqual(result['duration'], '1:01:01')
        self.assertEqual(result['channel'], 'Canal')
        self.assertEqual(video_metadata({'duration': float('nan')})['duration'], '—')

    def test_history_extensions_and_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = LocalStore(tmp)
            store.record('Vídeo A', 'youtu.be/abcdefghijk', 'MP4', '1080p', tmp,
                         {'channel': 'Canal Azul', 'size': 1024, 'duration': '12:00'}, '60 FPS')
            store.record('Áudio B', 'youtu.be/12345678901', 'MP3', '192 kbps', tmp)
            entries = store.history()
            self.assertEqual(history_stats(entries)[:2], (2, 1024))
            self.assertEqual(filter_history(entries, 'CANAL AZUL', 'MP4')[0]['fps'], '60 FPS')
            self.assertEqual(len(filter_history(entries, mode='MP3')), 1)
            self.assertEqual(filter_history(entries, 'inexistente'), [])
            store.clear_history()
            self.assertEqual(history_stats(store.history()), (0, 0, '—'))

    def test_preferences(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = LocalStore(tmp)
            self.assertTrue(store.app_preferences()['notify'])
            store.save_app_preferences({'notify': False, 'open_folder': True, 'audio_quality': '320 kbps'})
            self.assertFalse(store.app_preferences()['notify'])
            self.assertEqual(store.app_preferences()['audio_quality'], '320 kbps')

    @patch('dependencies.shutil.which', return_value=None)
    def test_missing_tool(self, _):
        self.assertIsNone(tool_version('Deno'))
