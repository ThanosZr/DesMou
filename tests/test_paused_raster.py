"""Interleave real worker command shapes without sending signals to processes."""
import unittest
from unittest.mock import Mock, patch

from tools import aux_windows_e2e as aux


class RasterSelection(unittest.TestCase):
    def test_text_can_start_after_ready_before_the_next_render(self):
        for worker, suffix in (('pdf_worker.py', []), ('pdf_wasm_worker.py', []),
                               ('pdf_wasm_worker.py', ['compiled'])):
            with self.subTest(worker=worker, suffix=suffix), patch.object(aux.os, 'kill') as stop, \
                    patch.object(aux.signal, 'SIGSTOP', 19, create=True):
                pause = aux.PausedRaster(2, 100)
                pause.popen = Mock(side_effect=lambda cmd: Mock(pid=object()))
                def spawn(*args):
                    return pause(['python', '-I', worker, *args, *suffix])
                spawn('text', '1')
                spawn('texts', '2', '100')
                spawn('1', '100')
                spawn('2', '90')
                self.assertFalse(pause.spawned.is_set())
                stop.assert_not_called()
                child = spawn('2', '100')
                spawn('2', '100')
                self.assertTrue(pause.spawned.is_set())
                self.assertEqual(pause.children, [child])
                stop.assert_called_once_with(child.pid, aux.signal.SIGSTOP)
