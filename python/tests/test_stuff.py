import monocle_portal as mon
import pytest
import numpy as np
from dataclasses import dataclass
import operator
import pathlib


# parse an entity from a setpos cmd
def test_parse_from_setpos():
    ent = mon.PlayerEntity.from_str("setpos 558.562500 246.375000 12.656250;", crouched=False)
    assert np.array_equal(np.float32(ent.origin), np.float32((558.562500, 246.375000, 12.656250)))


# test basic VAG and return result types/values
def test_vag_unpack_result():
    blue = mon.Portal(
        pos=(255.96875, -161.01294, 54.031242),
        ang=(-0., 180., 0.),
    )
    orange = mon.Portal(
        pos=(-127.96875, -191.24300, 182.03125),
        ang=(0., 0., 0.),
    )
    pp = mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE)
    ent = mon.PlayerEntity.from_center((-127.96876, -191.24300, 182.03125), crouched=True)

    res = mon.generate_chain(pp, ent)

    assert res.max_teleports_exceeded == False
    assert res.cumulative_teleports == -1
    assert res.total_teleports == 3

    assert isinstance(res.final_entity, mon.PlayerEntity)
    assert res.final_entity.crouched == True
    # cpp should always return positions as numpy arrays
    assert isinstance(res.final_entity.origin, np.ndarray)
    assert res.final_entity.origin.dtype == np.float32
    assert res.final_entity.get_center() == pytest.approx(
        (-511.906281, -221.473022, 310.031250), abs=1e-4)

    assert len(res.entities) == 4
    assert res.entities[-1] == res.final_entity
    assert list(res.teleport_colors) == [mon.Color.ORANGE, mon.Color.BLUE, mon.Color.BLUE]

    assert list(res.portal_plane_diffs) == [
        mon.PointToPortalUlpDist(n_ulps=0, axis=0, point_was_behind_portal=True),
        mon.PointToPortalUlpDist(n_ulps=1, axis=0, point_was_behind_portal=True),
        mon.PointToPortalUlpDist(n_ulps=1, axis=0, point_was_behind_portal=False),
        None,
    ]


# test game version
@pytest.mark.parametrize(
    "gv, expected_cum_tps",
    [
        pytest.param(mon.GameVersion.PRE_STEAMPIPE, 1, id="unpack (should fail)"),
        pytest.param(mon.GameVersion.STEAMPIPE, -1, id="steampipe (should work)"),
    ],
)
def test_vag_steampipe(gv, expected_cum_tps):
    blue = mon.Portal(
        pos=(103.167419, 330.650452, 255.96875),
        ang=(90., 28.7593117, 0.),
    )
    orange = mon.Portal(
        pos=(-448., 0.03125, 25.9501991),
        ang=(0., 90., 0.),
    )
    pp = mon.PortalPair(blue, orange, last_placed=mon.Color.ORANGE)
    ent = mon.PlayerEntity((112.3395, 341.753265, 237.968765), crouched=True)
    opts = mon.ChainOptions()
    opts.game_version = gv

    res = mon.generate_chain(pp, ent, opts)

    assert res.cumulative_teleports == expected_cum_tps


@dataclass
class SampleGenParams:
    pp: mon.PortalPair
    ent: mon.PlayerEntity
    opts: mon.ChainOptions


# setup generate_chain parameters for a working special VAG
@pytest.fixture
def sample_gen_params() -> SampleGenParams:
    blue = mon.Portal(pos=(255.96875, -223.96875, 54.031242), ang=(-0., 180., 0.))
    orange = mon.Portal(pos=(-127.96875, -191.24300, 182.03125), ang=(0., 0., 0.))
    ent = mon.PlayerEntity.from_center((-127.96876, -191.24300, 182.03125), crouched=True)
    ent.origin = list(ent.origin)  # convert to list so we can modify elements
    return SampleGenParams(
        pp=mon.PortalPair(blue, orange, last_placed=mon.Color.BLUE),
        ent=ent,
        opts=mon.ChainOptions(entry_portal=mon.Color.ORANGE),
    )


# test that the fixture actually works
def test_5_teleport_chain(sample_gen_params):
    res = mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)
    assert res.total_teleports == 5
    assert res.cumulative_teleports == 1
    print(sample_gen_params.pp.new_location_cmd())


# all of these should throw TypeError from C++
@pytest.mark.parametrize(
    "setter",
    [
        pytest.param(lambda p: setattr(p, "pp", None), id="int portal pair"),
        pytest.param(lambda p: setattr(p.pp, "orange", None), id="null orange portal"),
        pytest.param(lambda p: setattr(p.pp.blue, "pos", None), id="null blue pos"),
        pytest.param(lambda p: setattr(p.pp.orange, "ang", None), id="null orange ang"),
        pytest.param(lambda p: setattr(p, "ent", True), id="bool ent"),
        pytest.param(lambda p: setattr(p.ent, "origin", True), id="bool ent pos"),
        pytest.param(lambda p: operator.setitem(
            p.ent.origin, 1, "fart"), id="string ent pos element"
        ),
        pytest.param(lambda p: setattr(
            p.opts, "max_teleports", 2**100), id="max_teleports too big to fit in int"
        ),
        pytest.param(lambda p: setattr(
            p.opts, "project_to_first_portal", "goog"), id="string project"
        ),
    ]
)
def test_raises_type_err(sample_gen_params, setter):
    setter(sample_gen_params)
    with pytest.raises(TypeError):
        mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)


# all of these should throw ValueError from C++
@pytest.mark.parametrize(
    "setter",
    [
        pytest.param(lambda p: setattr(p.opts, "entry_portal", 0), id="bad entry portal"),
        pytest.param(lambda p: setattr(p.pp, "last_placed", 3), id="bad last placed portal"),
        pytest.param(lambda p: setattr(p.opts, "game_version", 1), id="bad game version"),
        pytest.param(
            lambda p: setattr(p, "ent", mon.BallEntity((1, 2, 3), 0.01)),
            id="ball too small",
        ),
    ]
)
def test_raises_value_err(sample_gen_params, setter):
    setter(sample_gen_params)
    with pytest.raises(ValueError):
        mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)


# we should accept any array-like crap (gross)
@pytest.mark.parametrize(
    "pos_type",
    [
        pytest.param(list, id='list'),
        pytest.param(tuple, id='tuple'),
        pytest.param(np.float32, id='np.array[float32]'),
        pytest.param(np.float64, id='np.array[float64]'),
    ]
)
def test_pos_types(sample_gen_params, pos_type: type):
    sample_gen_params.pp.blue.pos = pos_type(sample_gen_params.pp.blue.pos)
    sample_gen_params.pp.orange.pos = pos_type(sample_gen_params.pp.orange.pos)
    sample_gen_params.ent.origin = pos_type(sample_gen_params.ent.origin)


@pytest.mark.parametrize(
    "enable",
    [
        pytest.param(False, id="disable"),
        pytest.param(True, id="enable"),
    ],
)
@pytest.mark.parametrize(
    "dump_type",
    [
        mon.RecordFlags.MINI_DUMP,
        mon.RecordFlags.FLOWCHART_DUMP,
        mon.RecordFlags.PRECISION_DUMP,
    ],
    ids=lambda f: f.name,
)
def test_dump_type(sample_gen_params, enable: bool, dump_type: mon.RecordFlags):
    sample_gen_params.opts.record_flags = mon.RecordFlags(enable * dump_type)
    res = mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)

    # just check if the result type is None or a string, don't check the content

    if enable and dump_type == mon.RecordFlags.MINI_DUMP:
        assert isinstance(res.mini_dump, str)
    else:
        assert res.mini_dump is None

    if enable and dump_type == mon.RecordFlags.FLOWCHART_DUMP:
        assert isinstance(res.flowchart_dump, str)
    else:
        assert res.flowchart_dump is None

    if enable and dump_type == mon.RecordFlags.PRECISION_DUMP:
        assert isinstance(res.precision_dump, str)
    else:
        assert res.precision_dump is None
        assert res.precision_dump_as_graphviz is None


@pytest.fixture
def dump_dir():
    dd = pathlib.Path(pathlib.Path(__file__).parent, "dumps")
    dd.mkdir(exist_ok=True)
    return dd


@pytest.mark.parametrize(
    "dump_type, file_name",
    [
        pytest.param(
            mon.RecordFlags.MINI_DUMP,
            "mini_dump.txt",
            id=mon.RecordFlags.MINI_DUMP.name,
        ),
        pytest.param(
            mon.RecordFlags.FLOWCHART_DUMP,
            "flowchart_dump.gv",
            id=mon.RecordFlags.FLOWCHART_DUMP.name,
        ),
        pytest.param(
            mon.RecordFlags.PRECISION_DUMP,
            "precision_dump.csv",
            id=mon.RecordFlags.PRECISION_DUMP.name,
        ),
    ],
)
def test_dump_content(sample_gen_params, dump_dir, dump_type: mon.RecordFlags, file_name: str):
    sample_gen_params.opts.record_flags = dump_type
    res = mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)

    if dump_type == mon.RecordFlags.MINI_DUMP:
        dump = res.mini_dump
    elif dump_type == mon.RecordFlags.FLOWCHART_DUMP:
        dump = res.flowchart_dump
    elif dump_type == mon.RecordFlags.PRECISION_DUMP:
        dump = res.precision_dump
    pathlib.Path(dump_dir, file_name).write_text(dump)
    pytest.skip(f"check '{dump_dir.name}/{file_name}'")


def test_precision_dump_as_graphviz(sample_gen_params, dump_dir):
    sample_gen_params.opts.record_flags = mon.RecordFlags.PRECISION_DUMP
    res = mon.generate_chain(sample_gen_params.pp, sample_gen_params.ent, sample_gen_params.opts)
    try:
        gv = res.precision_dump_as_graphviz
    except ImportError:
        pytest.skip("pandas is not installed")
    file_name = 'precision_dump.gv'
    pathlib.Path(dump_dir, file_name).write_text(gv)
    pytest.skip(f"check '{dump_dir.name}/{file_name}'")


def test_angle_matrix():
    f, r, u = mon.angle_matrix((40, 50, 60))

    assert f == pytest.approx((0.492403895, 0.586824059, -0.642787576), abs=1e-4)
    assert r == pytest.approx((0.0252013206, -0.747828066, -0.663414001), abs=1e-4)
    assert u == pytest.approx((0.870001912, -0.310468525, 0.383022189), abs=1e-4)


# should return entity lists and such, but they should have length 0
def test_empty_chain():
    pp = mon.PortalPair(
        blue=mon.Portal((0, 0, 0), (0, 0, 0)),
        orange=mon.Portal((100, 100, 100), (0, 0, 0)),
        last_placed=mon.Color.BLUE,
    )
    ent = mon.PlayerEntity((1000, 1000, 1000), crouched=False)
    opts = mon.ChainOptions()
    opts.project_to_first_portal = False
    opts.entry_portal = mon.Color.BLUE
    opts.record_flags = mon.RecordFlags.ALL()

    res = mon.generate_chain(pp, ent, opts)

    assert len(res.entities) == 1
    assert res.teleport_colors == tuple()
    assert len(res.portal_plane_diffs) == 1


def test_new_location_round_trip(sample_gen_params):
    old_pp = sample_gen_params.pp
    cmd = old_pp.new_location_cmd()
    new_pp = mon.PortalPair.from_new_location_cmd(cmd)

    assert old_pp.last_placed == new_pp.last_placed
    np.testing.assert_equal(np.float32(old_pp.blue.pos), new_pp.blue.pos)
    np.testing.assert_equal(np.float32(old_pp.blue.ang), new_pp.blue.ang)
    np.testing.assert_equal(np.float32(old_pp.orange.pos), new_pp.orange.pos)
    np.testing.assert_equal(np.float32(old_pp.orange.ang), new_pp.orange.ang)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
