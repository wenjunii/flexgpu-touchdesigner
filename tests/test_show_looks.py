import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from touchdesigner import show_looks as installer
from touchdesigner import show_looks_runtime as looks
from touchdesigner import validate_show_controls as validation


CONSTANT = "constant"


class Par:
    def __init__(self, name, value, writes):
        self.name, self.value, self.writes = name, value, writes
        self.readOnly, self.isCustom, self.enable = False, True, True
        self.mode, self.convert = CONSTANT, lambda value: value

    def eval(self):
        return self.value

    @property
    def val(self):
        return self.value

    @val.setter
    def val(self, value):
        self.writes.append((self.name, value))
        self.value = self.convert(value)


class Node:
    def __init__(self, path, writes, **parameters):
        self.path, self.children, self.storage = path, {}, {}
        self.par = SimpleNamespace(**{name: Par(name, v, writes) for name, v in parameters.items()})
        self.customPages, self.nodeX, self.nodeY = [], 0, 0

    def op(self, name):
        return self.children.get(name)

    def store(self, key, value):
        self.storage[key] = value

    def fetch(self, key, default=None):
        return self.storage.get(key, default)


class Scene(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="flexgpu-looks-test-")
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name).resolve()
        self.folder = self.repo / "projects"
        self.folder.mkdir()
        self.project = SimpleNamespace(folder=str(self.folder), name="FlexShow-looks-stage-3080.1.toe")
        self.toe = self.folder / self.project.name
        self.backup = self.folder / "FlexShow-accepted-3080.toe"
        self.toe.write_bytes(bytes(1024))
        self.backup.write_bytes(bytes(1024))
        self.writes = []
        self.root = Node("/project1/flexgpu", self.writes)
        self.pipe = Node(looks.PIPE, self.writes, Displaymode="single")
        self.root.children["WORKING_PIPELINE"] = self.pipe
        fields = {**looks.COMMON, **looks.LAYOUT["single"], **looks.LAYOUT["panoramic_wrap"],
                  **looks.LAYOUT["artistic_multi_angle"], "Moge2scale": (0.5, 2.5),
                  "Depthanythingscale": (0.5, 2.5)}
        values = {key: low if isinstance(low, str) else (low + hi) / 2 for key, (low, hi) in fields.items()}
        self.show = Node(looks.SHOW, self.writes, Qualityprofile=looks.PROFILE, Experience="installation",
                         Geometryprovider="moge2", Displaymode="single", Completionmode="fog",
                         Wallwidth=1920, Wallheight=1080, Lookname="crisp-look", Pointbudget=147456,
                         Audioenabled=False, Gpuindex=0, **values)
        self.adapter = Node(looks.PIPE + "/SOURCES/STREAMDIFFUSION_ADAPTER", self.writes, Geometrysource="moge2")
        for name in looks.GEOMETRY_BRIDGES:
            self.adapter.children[name] = Node(self.adapter.path + "/" + name, self.writes, Profile=looks.PROFILE)
        self.role = Node(looks.PIPE + "/ROLE_BRIDGE", self.writes, Mode="local")
        self.completion = Node(looks.PIPE + "/COMPLETION", self.writes, Mode="fog")
        self.pipe.children.update({"SHOW_CONTROL": self.show, "ROLE_BRIDGE": self.role,
                                   "COMPLETION": self.completion, "SOURCES/STREAMDIFFUSION_ADAPTER": self.adapter})
        self.session = looks.LookSession()

    @property
    def look_file(self):
        return self.repo / looks.DIRECTORY / (self.show.par.Lookname.eval() + ".json")

    def pulse(self, name, expected, *, expected_profile=looks.PROFILE):
        result = self.session.pulse(name, self.pipe, self.show, self.repo, self.project.folder,
                                    self.project.name, CONSTANT, expected_profile=expected_profile)
        self.assertEqual(result["status"], expected, result)
        return result["message"]

    def stage_5090(self):
        self.project.name = "FlexShow-looks-stage-5090.1.toe"
        self.toe = self.folder / self.project.name
        self.backup = self.folder / "FlexShow-accepted-5090.toe"
        self.toe.write_bytes(bytes(1024))
        self.backup.write_bytes(bytes(1024))
        self.show.par.Qualityprofile.value = "5090"
        for name in looks.GEOMETRY_BRIDGES:
            self.adapter.op(name).par.Profile.value = "5090"
        return dict(backup_path=self.backup, working_name=self.project.name, expected_profile="5090")


class RuntimeTests(Scene):
    def test_5090_session_is_explicit_and_uses_only_5090_looks(self):
        self.pulse("Looksave", "saved")
        laptop = self.look_file
        contents = laptop.read_bytes()
        self.stage_5090()
        workstation = self.repo / looks.DIRECTORY.with_name("5090") / laptop.name
        self.pulse("Looksave", "refused")
        self.assertFalse(workstation.exists())
        self.pulse("Lookpreview", "refused", expected_profile="5090")
        self.pulse("Looksave", "saved", expected_profile="5090")
        self.assertEqual(json.loads(workstation.read_bytes())["context"]["profile"], "5090")
        self.assertEqual(laptop.read_bytes(), contents)

        self.show.par.Brightness.value = 0.5
        self.pulse("Lookpreview", "preview", expected_profile="5090")
        bridge = self.adapter.op("DEPTH_ANYTHING_GEOMETRY_BRIDGE").par.Profile
        bridge.value = looks.PROFILE
        self.pulse("Lookapply", "refused", expected_profile="5090")
        self.assertEqual(self.writes, [])
        bridge.value = "5090"
        self.pulse("Lookpreview", "preview", expected_profile="5090")
        self.assertIn("5090 /", self.session.details[0])
        self.pulse("Lookapply", "applied", expected_profile="5090")
        self.assertEqual(self.show.par.Brightness.eval(), 0.0)
        self.pulse("Lookundo", "undone", expected_profile="5090")
        self.assertEqual(self.show.par.Brightness.eval(), 0.5)

        imported = json.loads(contents)
        imported["name"] = "wrong-profile"
        workstation.with_name("wrong-profile.json").write_text(json.dumps(imported), encoding="utf-8")
        self.show.par.Lookname.value = "wrong-profile"
        self.assertIn("differs", self.pulse("Lookpreview", "refused", expected_profile="5090"))
        self.assertEqual(laptop.read_bytes(), contents)

    def test_round_trip_each_layout_and_both_providers(self):
        original_toe = self.toe.read_bytes()
        for i, provider in enumerate(looks.PROVIDER_SCALE):
            for j, layout in enumerate(looks.LAYOUT):
                with self.subTest(provider=provider, layout=layout):
                    self.show.par.Geometryprovider.value = self.adapter.par.Geometrysource.value = provider
                    self.show.par.Displaymode.value = self.pipe.par.Displaymode.value = layout
                    self.show.par.Lookname.value = f"look-{i}-{j}"
                    expected_fields = set(looks.COMMON) | set(looks.LAYOUT[layout]) | {looks.PROVIDER_SCALE[provider]}
                    self.writes.clear()
                    self.pulse("Looksave", "saved")
                    contents = self.look_file.read_bytes()
                    saved = json.loads(contents)["values"]
                    self.assertEqual(set(saved), expected_fields)
                    new_brightness = 0.35 if saved["Brightness"] != 0.35 else 0.0
                    style, low, high = {"single": ("Surfacefovdegrees", 55.0, 60.0),
                                        "panoramic_wrap": ("Wrapyawdegrees", 20.0, 30.0),
                                        "artistic_multi_angle": ("Rightwallpanhorizontaldegrees", -10.0, 10.0)}[layout]
                    new_style = low if saved[style] != low else high
                    self.show.par.Brightness.value = new_brightness
                    getattr(self.show.par, style).value = new_style
                    self.pulse("Lookapply", "refused")
                    self.pulse("Lookpreview", "preview")
                    self.assertTrue(any(text.startswith("Brightness:") for text in self.session.details))
                    self.assertEqual(self.writes, [])
                    self.pulse("Lookapply", "applied")
                    self.assertEqual(self.show.par.Brightness.eval(), saved["Brightness"])
                    self.assertEqual(getattr(self.show.par, style).eval(), saved[style])
                    self.pulse("Lookundo", "undone")
                    self.assertEqual(self.show.par.Brightness.eval(), new_brightness)
                    self.assertEqual(getattr(self.show.par, style).eval(), new_style)
                    self.assertEqual({name for name, _ in self.writes}, {"Brightness", style})
                    self.assertEqual(self.look_file.read_bytes(), contents)
                    self.pulse("Lookundo", "refused")
        self.assertEqual(self.toe.read_bytes(), original_toe)

    def test_artistic_direction_menu_is_restored_as_a_value_only(self):
        self.show.par.Displaymode.value = self.pipe.par.Displaymode.value = "artistic_multi_angle"
        p = self.show.par.Artisticoffsetdirection
        self.pulse("Looksave", "saved")
        p.value = "inward"
        self.pulse("Lookpreview", "preview")
        self.pulse("Lookapply", "applied")
        self.assertEqual(p.eval(), "outward")
        self.pulse("Lookundo", "undone")
        self.assertEqual(p.eval(), "inward")
        self.assertEqual(p.mode, CONSTANT)

    def test_scope_and_actual_route_mismatch_are_read_only(self):
        self.pulse("Looksave", "saved")
        for par, invalid in ((self.show.par.Qualityprofile, "5090"), (self.role.par.Mode, "send_tcp"),
                             (self.show.par.Experience, "vr"), (self.adapter.par.Geometrysource, "depth_anything"),
                             (self.show.par.Displaymode, "panoramic_wrap"), (self.show.par.Wallwidth, 2048),
                             (self.completion.par.Mode, "hybrid")):
            with self.subTest(parameter=par.name):
                original, par.value = par.value, invalid
                self.pulse("Lookpreview", "refused")
                par.value = original
        self.show.par.Geometryprovider.value = self.adapter.par.Geometrysource.value = "depth_anything"
        self.assertIn("differs", self.pulse("Lookpreview", "refused"))
        self.project.name = "FlexShow-looks-stage-5090.toe"
        self.assertIn("3080", self.pulse("Looksave", "refused"))
        self.assertEqual(self.writes, [])

    def test_protected_controls_are_skipped_on_save_and_never_overwritten(self):
        self.show.par.Brightness.mode = "expression"
        self.show.par.Contrast.mode = "export"
        self.show.par.Gamma.mode = "bind"
        self.show.par.Saturation.readOnly = True
        self.show.par.Pointsize.enable = False
        self.pulse("Looksave", "saved")
        self.assertEqual(len(self.session.details), 5)
        saved = json.loads(self.look_file.read_bytes())["values"]
        self.assertFalse({"Brightness", "Contrast", "Gamma", "Saturation", "Pointsize"} & saved.keys())
        self.show.par.Fogdensity.value = 0.15
        self.pulse("Lookpreview", "preview")
        self.show.par.Fogdensity.mode = "bind"
        self.pulse("Lookapply", "refused")
        self.assertEqual(self.show.par.Fogdensity.mode, "bind")
        self.assertEqual(self.writes, [])

    def test_rechecks_file_selection_and_current_snapshot_before_applying(self):
        self.pulse("Looksave", "saved")
        self.show.par.Brightness.value = 0.2
        self.pulse("Lookpreview", "preview")
        payload = json.loads(self.look_file.read_bytes())
        payload["values"]["Brightness"] = 0.7
        self.look_file.write_text(json.dumps(payload), encoding="utf-8")
        self.assertIn("Preview again", self.pulse("Lookapply", "refused"))
        self.pulse("Lookpreview", "preview")
        self.show.par.Fogdensity.value = 0.12
        self.assertIn("Preview again", self.pulse("Lookapply", "refused"))
        self.pulse("Lookpreview", "preview")
        self.show.par.Lookname.value = "another-look"
        self.assertIn("Preview", self.pulse("Lookapply", "refused"))
        self.assertEqual(self.writes, [])

    def test_undo_leaves_later_manual_edits_untouched(self):
        self.pulse("Looksave", "saved")
        self.show.par.Brightness.value = 0.2
        self.pulse("Lookpreview", "preview")
        self.pulse("Lookapply", "applied")
        self.show.par.Brightness.value = 0.6
        self.writes.clear()
        self.assertIn("manual edits", self.pulse("Lookundo", "refused"))
        self.assertEqual(self.show.par.Brightness.eval(), 0.6)
        self.assertEqual(self.writes, [])

    def test_readback_failure_rolls_back_earlier_writes(self):
        self.pulse("Looksave", "saved")
        self.show.par.Brightness.value = 0.2
        self.show.par.Pointsize.value = 4.5
        self.show.par.Pointsize.convert = lambda value: min(4.5, value)
        self.pulse("Lookpreview", "preview")
        self.assertIn("Previous look values were restored", self.pulse("Lookapply", "refused"))
        self.assertEqual(self.show.par.Brightness.eval(), 0.2)
        self.assertEqual(self.show.par.Pointsize.eval(), 4.5)
        self.assertIsNone(self.session.undo)
        self.assertIn(("Brightness", 0.0), self.writes)
        self.assertIn(("Brightness", 0.2), self.writes)

    def test_unverified_rollback_does_not_claim_success_or_replace_a_binding(self):
        self.pulse("Looksave", "saved")
        self.show.par.Brightness.value = 0.2
        p = self.show.par.Pointsize
        p.value = 4.5

        def driven(value):
            p.mode = "bind"
            return value

        p.convert = driven
        self.pulse("Lookpreview", "preview")
        self.assertIn("Do not save", self.pulse("Lookapply", "refused"))
        self.assertEqual(p.mode, "bind")
        self.assertIsNone(self.session.undo)

    def test_invalid_values_routes_and_file_names_fail_closed(self):
        self.pulse("Looksave", "saved")
        original = self.look_file.read_bytes()
        self.assertIn("exists", self.pulse("Looksave", "refused"))
        self.assertEqual(self.look_file.read_bytes(), original)
        for extra in ({"Brightness": float("nan")}, {"Fogdensity": 9.0}, {"Gpuindex": 0},
                      {"Depthanythingscale": 1.1}, {"Wrapyawdegrees": 3.0}):
            payload = json.loads(original)
            payload["values"].update(extra)
            self.look_file.write_text(json.dumps(payload), encoding="utf-8")
            self.pulse("Lookpreview", "refused")
        self.look_file.write_bytes(b" " * (looks.MAX_BYTES + 1))
        self.assertIn("size limit", self.pulse("Lookpreview", "refused"))
        for name in ("../other", "a\\other", "nul", "com1", "a.json"):
            self.show.par.Lookname.value = name
            self.pulse("Looksave", "refused")
        self.assertEqual(self.writes, [])

    def test_stored_directory_reparse_point_is_refused(self):
        info = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=1024)
        lstat = Path.lstat
        with patch.object(Path, "lstat", lambda path: info if path == self.repo / "runtime" else lstat(path)):
            self.assertIn("links or junctions", self.pulse("Looksave", "refused"))
        self.assertFalse((self.repo / "runtime").exists())

    def test_every_look_control_is_in_the_reviewed_public_inventory(self):
        allowed = set(validation.VALUE_CONTROLS)
        for provider in looks.PROVIDER_SCALE:
            for layout in looks.LAYOUT:
                self.assertLessEqual(set(looks._spec(dict(provider=provider, layout=layout))), allowed)


class InstallerTests(Scene):
    def setUp(self):
        super().setUp()
        del self.show.par.Lookname
        for guard in (patch.object(installer, "_checkout", return_value=self.repo),
                      patch.object(installer.rp, "_symbol", return_value=self.project)):
            guard.start()
            self.addCleanup(guard.stop)
        self.options = dict(backup_path=self.backup, working_name=self.project.name)

    def test_preview_refuses_wrong_project_rollback_and_owned_names_without_building(self):
        with patch.object(installer.rp, "_ensure") as create:
            result = installer.preview_install(self.root, **self.options)
            self.assertEqual(result["action"], "add_show_looks")
            self.assertFalse(result["applied"])
            with self.assertRaisesRegex(ValueError, "exact named staging TOE"):
                installer.install(self.root, **dict(self.options, working_name="other-3080.toe"))
            with self.assertRaisesRegex(ValueError, "distinct saved"):
                installer.install(self.root, **dict(self.options, backup_path=self.toe))
            self.show.par.Qualityprofile.value = "5090"
            with self.assertRaisesRegex(ValueError, "profile"):
                installer.install(self.root, **self.options)
            self.show.par.Qualityprofile.value = looks.PROFILE
            self.show.customPages.append(SimpleNamespace(name=installer.PAGE))
            with self.assertRaisesRegex(RuntimeError, "user owned"):
                installer.install(self.root, **self.options)
            create.assert_not_called()
        self.assertEqual(self.writes, [])

    def test_combined_preflight_verifies_all_four_panels_without_writes(self):
        options = self.stage_5090()
        ops = installer.rehearsal.ops
        self.adapter.children["STREAMDIFFUSION_HOST"] = object()
        for surface in ops.SURFACES:
            for name in ops.live_routes(surface):
                self.pipe.children[name] = SimpleNamespace(family="TOP")
        with patch.object(installer.rp, "_ensure") as build, \
                patch.object(installer.rehearsal, "_checkout", return_value=self.repo):
            plan = installer.preview_5090_handoff(self.root, **options)
            self.assertEqual(plan["readiness"]["action"], "add_readiness_tab")
            self.assertEqual(plan["show_ops"]["action"], "add_show_ops")
            self.assertEqual(plan["rehearsal"]["action"], "add_rehearsal_after_readiness")
            self.assertEqual(plan["show_looks"]["action"], "add_show_looks")
            self.assertFalse(plan["look_files_changed"])
            self.assertEqual(plan["worker_candidates"]["status"], "deferred")
            self.assertFalse(plan["applied"])
            self.assertFalse(plan["projector_mapping_changed"])
            with self.assertRaisesRegex(ValueError, "explicit 5090"):
                installer.preview_5090_handoff(self.root, **dict(options, expected_profile=looks.PROFILE))
            with self.assertRaisesRegex(ValueError, "named staging TOE"):
                installer.preview_5090_handoff(self.root, **dict(options, working_name="other-5090.toe"))
            with self.assertRaisesRegex(ValueError, "same-folder machine-local rollback"):
                installer.preview_5090_handoff(self.root, **dict(options, backup_path=self.toe))
            self.pipe.children[installer.NODE] = Node(looks.PIPE + "/" + installer.NODE, self.writes)
            with self.assertRaisesRegex(RuntimeError, "user owned"):
                installer.preview_5090_handoff(self.root, **options)
            build.assert_not_called()
        self.assertEqual(self.writes, [])
        self.assertFalse((self.repo / "runtime").exists())

    def test_install_only_owns_new_page_and_dat_bank_and_cold_reopen_is_idle(self):
        self._check_install(self.options)

    def test_5090_installer_binds_profile_into_embedded_callback(self):
        options = self.stage_5090()
        with self.assertRaisesRegex(ValueError, "tag does not match"):
            installer.preview_install(self.root, backup_path=self.backup, working_name=self.project.name)
        self._check_install(options)
        workstation = self.repo / looks.DIRECTORY.with_name("5090") / "crisp-look.json"
        self.assertTrue(workstation.is_file())
        self.assertFalse((self.repo / looks.DIRECTORY).exists())

    def _check_install(self, options):
        created, lookup, bindings = {}, {self.pipe.path: self.pipe}, {}

        def create(parent, kind, name, report):
            node = Node(parent.path + "/" + name, self.writes)
            parent.children[name] = node
            created[name], lookup[node.path] = kind, node
            return node

        def text(parent, name, content, report):
            dat = create(parent, "textDAT", name, report)
            dat.text = content
            if name == installer.RUNTIME:
                compiled = {}
                exec(content, compiled)
                dat.module = SimpleNamespace(**compiled)
            return dat

        def custom(show, page, kind, name, value, *, label):
            p = Par(name, value, self.writes)
            p.owner, p.page = show, page
            setattr(show.par, name, p)
            return p

        def bind(show, name, expr):
            bindings[name] = expr
            return True

        page = SimpleNamespace(name=installer.PAGE)
        with patch.multiple(installer.rp, _ensure=create, _text=text, _expr=bind, _custom=custom,
                            _page=lambda *_: page, _style=Mock(), _set=Mock(return_value=True)):
            result = installer.install(self.root, **options)
        self.assertEqual(result["context"]["profile"], options.get("expected_profile", looks.PROFILE))
        self.assertFalse(result["saved"])
        self.assertFalse(result["look_applied"])
        self.assertEqual(created, {installer.NODE: "baseCOMP", installer.CALLBACK: "parameterexecuteDAT",
                                   installer.RUNTIME: "textDAT", installer.DIFF: "textDAT"})
        bank = self.pipe.op(installer.NODE)
        self.assertEqual(bank.fetch("managed_owner"), installer.OWNER)
        self.assertTrue(self.show.par.Lookstatus.readOnly)
        self.assertEqual(self.writes, [])
        self.assertFalse((self.repo / "runtime").exists())
        self.assertEqual(self.toe.read_bytes(), bytes(1024))

        callback = dict(op=lookup.get, project=self.project, ParMode=SimpleNamespace(CONSTANT=CONSTANT))
        exec(bank.op(installer.CALLBACK).text, callback)
        runtime_dat = bank.op(installer.RUNTIME)
        pulse = callback["onPulse"]
        pulse(self.show.par.Looksave)
        self.show.par.Brightness.value = 0.25
        pulse(self.show.par.Lookpreview)
        self.assertIn("Brightness: 0.25 -> 0.0", bank.op(installer.DIFF).text)
        self.assertIn("Preview", eval(bindings[installer.STATUS], callback))
        cold = {}
        exec(runtime_dat.text, cold)
        runtime_dat.module = SimpleNamespace(**cold)
        self.assertEqual(eval(bindings[installer.STATUS], callback), looks.IDLE)
        pulse(self.show.par.Lookapply)
        self.assertIn("Preview this look", bank.op(installer.DIFF).text)
        self.assertEqual(self.writes, [])
        with self.assertRaisesRegex(RuntimeError, "already present"):
            installer.install(self.root, **options)


if __name__ == "__main__":
    unittest.main()
