from types import SimpleNamespace
import unittest
from unittest.mock import patch

from touchdesigner import show_ops as ops
from touchdesigner import show_ops_shaders as graphics


SCOPE = "/project1/flexgpu/WORKING_PIPELINE"


def par(value):
    return SimpleNamespace(eval=lambda: value)


class RoutingTests(unittest.TestCase):
    def test_all_program_views_follow_the_existing_layout_without_rewiring_it(self):
        for layout in ("single", "panoramic_wrap", "artistic_multi_angle"):
            node = SimpleNamespace(par=SimpleNamespace(Displaymode=par(layout)))
            for side in graphics.SURFACES:
                with self.subTest(layout=layout, side=side):
                    label = "ARTISTIC" if layout == "artistic_multi_angle" else "WRAP"
                    expected = "OUT_INSTALLATION" if side == "SINGLE" else f"OUT_TRIPLE_{label}_{side}"
                    actual = eval(ops._source_expr(SCOPE, side), {"op": lambda _path: node})
                    self.assertEqual(actual, SCOPE + "/" + expected)
        with self.assertRaises(ValueError):
            ops.live_routes("OUT_STEREO_PREVIEW")

    def test_only_explicit_pulses_change_the_one_shared_mode(self):
        mode = SimpleNamespace(val="live")
        env = {"parent": lambda: SimpleNamespace(par=SimpleNamespace(Programmode=mode))}
        exec(compile(ops.CALLBACK, "take", "exec"), env)
        self.assertNotIn("onFrameEnd", env)
        self.assertNotIn("onStart", env)
        self.assertEqual(ops.MODES, ("live", "standby", "test_card"))
        for pulse, desired in (("Opsstandby", "standby"), ("Opstestcard", "test_card"), ("Opslive", "live")):
            env["onPulse"](SimpleNamespace(name=pulse))
            self.assertEqual(mode.val, desired)
            env["onPulse"](SimpleNamespace(name="StopGeneratedworker"))
            self.assertEqual(mode.val, desired)

    def test_card_labels_are_unique_and_standby_spans_three_panels(self):
        cards = [graphics.card_source(side) for side in graphics.SURFACES]
        self.assertEqual(len(set(cards)), 4)
        for side, card in zip(graphics.SURFACES, cards):
            self.assertIn(f"LETTER_ROWS[{7 * len(side)}]", card)
            self.assertIn("uTDOutputInfo.res.zw", card)
            self.assertNotIn("sTD2DInputs", card)
        for index, side in enumerate(graphics.SURFACES[1:]):
            still = graphics.standby_source(side)
            self.assertIn(f"VIEW_OFFSET = {index}.0", still)
            self.assertIn("VIEW_COUNT = 3.0", still)
            self.assertNotIn("sTD2DInputs", still)
        self.assertIn("VIEW_COUNT = 1.0", graphics.standby_source("SINGLE"))


class GuardTests(unittest.TestCase):
    def fixture(self, role="local"):
        show = SimpleNamespace(customPages=[], par=SimpleNamespace(
            Experience=par("installation"), Wallwidth=par(1920), Wallheight=par(1080)))
        children = {name: SimpleNamespace(family="TOP")
                    for surface in graphics.SURFACES for name in ops.live_routes(surface)}
        children["ROLE_BRIDGE"] = SimpleNamespace(par=SimpleNamespace(Mode=par(role)))
        return SimpleNamespace(op=children.get), show, children

    def test_named_install_uses_backup_guard_and_checks_local_role_and_sources(self):
        pipe, show, children = self.fixture()
        with patch.object(ops.readiness, "_target", return_value=(pipe, show)) as target:
            self.assertEqual(ops._prepare("root", "3080ti_16gb", "rollback", "new-stage.toe"), (pipe, show))
            target.assert_called_once_with("root", "3080ti_16gb", "rollback", working_name="new-stage.toe")
            children["OUT_TRIPLE_WRAP_LEFT"] = None
            with self.assertRaisesRegex(RuntimeError, "Missing public live wall TOP"):
                ops._prepare("root", "3080ti_16gb", "rollback", "new-stage.toe")
            children["ROLE_BRIDGE"].par.Mode = par("receive_tcp")
            with self.assertRaisesRegex(ValueError, "local installation"):
                ops._prepare("root", "3080ti_16gb", "rollback", "new-stage.toe")

    def test_refuses_user_owned_names_even_if_the_existing_control_is_false(self):
        pipe, show, children = self.fixture()
        with patch.object(ops.readiness, "_target", return_value=(pipe, show)):
            with self.assertRaisesRegex(ValueError, "exact named staging"):
                ops._prepare("root", "3080ti_16gb", "rollback", None)
            show.par.Opsstandby = False
            with self.assertRaisesRegex(RuntimeError, "user-owned"):
                ops._prepare("root", "3080ti_16gb", "rollback", "new-stage.toe")
            del show.par.Opsstandby
            children[ops.NODE] = SimpleNamespace(fetch=lambda *args: "different owner")
            with self.assertRaisesRegex(RuntimeError, "user-owned"):
                ops._prepare("root", "3080ti_16gb", "rollback", "new-stage.toe")


if __name__ == "__main__":
    unittest.main()
