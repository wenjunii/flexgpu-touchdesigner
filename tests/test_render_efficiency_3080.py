import unittest
from types import SimpleNamespace as NS
from unittest.mock import patch

from touchdesigner import render_efficiency_3080 as upgrade
from touchdesigner import render_efficiency_runtime as runtime


class Value:
    def __init__(self, value):
        self.val = value
        self.mode = 'ParMode.CONSTANT'

    def eval(self):
        return self.val


class SamplingTests(unittest.TestCase):
    def test_sampling_never_overruns_or_upsamples(self):
        for w, h in [(384, 384), (512, 288), (512, 284), (1, 1024), (4096, 1), (0, 0)]:
            for budget in (1, 1000, 60000, 120000, 147456, 262144):
                x, y = runtime.grid(w, h, budget)
                self.assertTrue(1 <= x <= max(1, w))
                self.assertTrue(1 <= y <= max(1, h))
                self.assertLessEqual(x * y, budget)
                if 0 < w * h <= budget:
                    self.assertEqual((x, y), (w, h))
                elif w > 1 and h > 1 and budget >= 1000:
                    self.assertLess(abs(x / y - w / h), 0.1)

    def test_pointkeep_is_relative_to_full_grid(self):
        render = NS(op=lambda _: NS(width=384, height=384),
                    par=NS(Maxpoints=Value(120000), Pointkeep=Value(0.68)))
        x, y, thin = runtime.sampling(render)
        self.assertAlmostEqual((1 - (1 - thin) ** 3) * x * y, 384**2 * 0.68)
        render.par.Maxpoints.val = 60000
        self.assertEqual(runtime.sampling(render), (245, 244, 1.0))
        render.par.Pointkeep.val = 0.0
        self.assertEqual(runtime.sampling(render)[2], 0.0)


class PreviewTests(unittest.TestCase):
    def test_switch_and_restore_only_existing_opted_in_previews(self):
        targets = [NS(name=n) for n in ('OUT_TRIPLE_ARTISTIC_LEFT', 'OUT_TRIPLE_WRAP_CENTER',
                                        'OUT_TRIPLE_ARTISTIC_RIGHT')]
        nodes = {t.name: t for t in targets}
        for i, t in enumerate(targets, 1):
            nodes['window' + str(i)] = NS(type='window', par=NS(winop=Value(t)), viewer=i != 3)
        pipe = NS(op=nodes.get)
        show = NS(parent=lambda: pipe, par=NS(Displaymode=Value('single'),
                                            Qualityprofile=Value('3080ti_16gb')))
        bindings = upgrade._bindings(pipe)
        self.assertEqual(len(bindings), 2)
        for mode, expected in [('single', [False, False, False]),
                               ('panoramic_wrap', [False, True, False]),
                               ('artistic_multi_angle', [True, False, False])]:
            show.par.Displaymode.val = mode
            runtime.sync_previews(show, bindings)
            self.assertEqual([nodes['window' + str(i)].viewer for i in (1, 2, 3)], expected)
            self.assertEqual([nodes['window' + str(i)].par.winop.eval() for i in (1, 2, 3)], targets)
        nodes['window1'].par.winop.val = NS(name='custom_view')
        show.par.Displaymode.val = 'single'
        runtime.sync_previews(show, bindings)
        self.assertTrue(nodes['window1'].viewer)
        for profile in ('5090', '4090'):
            show.par.Qualityprofile.val = profile
            show.par.Displaymode.val = 'panoramic_wrap'
            runtime.sync_previews(show, bindings)
            self.assertFalse(nodes['window2'].viewer)

    def test_profile_guard_precedes_edits(self):
        with patch.object(upgrade.ready, '_prepare_install', side_effect=ValueError) as guard:
            with self.assertRaises(ValueError):
                upgrade.install(None, working_name='stage-5090.toe', backup_path='other.toe')
            guard.assert_called_once_with(None, '3080ti_16gb', 'other.toe', 'stage-5090.toe')


class FeedbackTests(unittest.TestCase):
    def test_only_fresh_source_frames_can_reseed(self):
        for new in (False, True):
            for valid in (False, True):
                params = NS(Newframe=new, Sourcevalid=valid)
                scope = {'parent': lambda: NS(par=params)}
                self.assertEqual(eval(upgrade.NEW, scope), int(new and valid))
                self.assertEqual(eval(upgrade.VALID, scope), int(valid))
        for code in upgrade.SHADERS.values():
            self.assertIn('uniform vec4 ' + upgrade.UNIFORM, code)
            self.assertIn('if (uFlexFrame.x > 0.5)', code)
            self.assertIn('state.b < 0.5', code)
            self.assertIn('smoothstep(', code)
            self.assertIn('TDOutputSwizzle', code)
            self.assertNotIn('sTD2DInputs[3]', code)
        self.assertIn('history.a < 0.001) ? rgb', upgrade.SHADERS['temporal_color'])
        self.assertIn('held = vec4(0.0)', upgrade.SHADERS['temporal_persistence'])

    def test_preview_and_reinstall_do_not_create_or_rewire(self):
        stage = NS(op=lambda name: object())
        with (patch.object(upgrade, '_prepare', return_value=(stage, '', [], [1]*4, [1]*2)),
              patch.object(upgrade.rp, '_ensure') as create,
              patch.object(runtime, 'sync_previews') as sync):
            args = dict(working_name='stage-3080.toe', backup_path='original-3080.toe')
            self.assertTrue(upgrade.preview_install(None, **args)['already_installed'])
            sync.assert_not_called()
            self.assertEqual(upgrade.install(None, **args)['status'], 'already_installed')
            create.assert_not_called()
            sync.assert_called_once_with(stage, [])
