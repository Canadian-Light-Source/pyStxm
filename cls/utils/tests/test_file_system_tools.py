import datetime
import os

import pytest

from cls.types.stxmTypes import PLACEHOLDER_FILENAME
from cls.utils import file_system_tools as fs
from cls.utils.file_system_tools import get_next_dir_in_seq_num, skip_non_standard_dirs


@pytest.fixture
def fixed_date(monkeypatch):
    class FixedDateTime(datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 19, tzinfo=tz)

    monkeypatch.setattr(fs.datetime, "datetime", FixedDateTime)


def test_skip_non_standard_dirs_matches_entire_name():
    names = [
        "A261219101",
        "Z000000000",
        "",
        "A26121910",
        "A2612191010",
        "A26121910x",
        "A261219101-extra",
        " A261219101",
        "A261219101\n",
        "a261219101",
        "1261219101",
        "A٢٦١٢١٩١٠١",
    ]

    assert skip_non_standard_dirs(names, prefix_char="C") == [
        "A261219101",
        "Z000000000",
    ]


def test_next_dir_in_seq_num_ignores_non_standard_directory_names(tmp_path):
    for name in ("A261219101", "A261219102-extra", "A99999999x"):
        (tmp_path / name).mkdir()

    assert get_next_dir_in_seq_num(tmp_path) == 261219102


def test_next_dir_in_seq_num_without_standard_directories(tmp_path):
    (tmp_path / "A261219101-extra").mkdir()

    assert get_next_dir_in_seq_num(tmp_path) == 0


def test_directory_sequence_uses_numeric_maximum_across_prefixes(tmp_path, fixed_date):
    for name in ("Z261219001", "A261219101", "Z99999999x"):
        (tmp_path / name).mkdir()
    (tmp_path / "Z999999999").touch()

    assert get_next_dir_in_seq_num(tmp_path) == 261219102
    assert fs.get_next_dir_in_seq(tmp_path, prefix_char="C") == "C261219102"


@pytest.mark.parametrize(
    "name",
    [
        "notes.txt", "A261219101-extra", "A261219101.hdf5.bak",
        "A261219101Xhdf5", "A261219101.hdf5\n", "a261219101.hdf5",
        "B261219101.hdf5", "A٢٦١٢١٩١٠١.hdf5", ".A261219101.hdf5",
        "A261219101_001.jpg", "A261219101.hdf5.tmp.bak",
    ],
)
def test_unrelated_files_do_not_affect_file_sequence(tmp_path, fixed_date, name):
    if os.name == "nt" and "\n" in name:
        pytest.skip("Windows does not permit newlines in filenames")
    (tmp_path / name).touch()

    assert fs.get_next_file_num_in_seq(tmp_path) == 261219000


@pytest.mark.parametrize(
    "name",
    [
        "A261219101", "A261219101.hdf5", "A261219101.hdf5.tmp",
        "A261219101.hdf5.final", "A261219101.hdf5.idx", "A261219101.hdf5.err",
    ],
)
def test_recognized_sequence_entries_reserve_their_number(tmp_path, name):
    (tmp_path / name).touch()

    assert fs.get_next_file_num_in_seq(tmp_path) == 261219102


def test_file_sequence_accounts_for_both_files_and_directories(tmp_path):
    (tmp_path / "A261219100.hdf5").touch()
    (tmp_path / "A261219105").mkdir()
    (tmp_path / "A261219103.hdf5.tmp").touch()
    (tmp_path / "A261219106.hdf5.bak").touch()

    assert fs.get_next_file_num_in_seq(tmp_path) == 261219106
    assert fs.get_next_seq_num(tmp_path, prefix_char="A") == 261219106


def test_directory_with_data_filename_reserves_that_filename(tmp_path):
    (tmp_path / "A261219101.hdf5").mkdir()

    assert fs.get_next_file_num_in_seq(tmp_path) == 261219102


def test_custom_extensions_are_matched_literally_and_forwarded(tmp_path, fixed_date):
    (tmp_path / "A261219100.nx+h5").touch()
    (tmp_path / "A261219101.nx+h5.tmp").touch()
    (tmp_path / "A261219999.nxxh5").touch()

    assert fs.get_next_file_num_in_seq(tmp_path, extension="nx+h5") == 261219102
    assert fs.get_next_seq_num(tmp_path, prefix_char="A", extension="nx+h5") == 261219102
    result = fs.master_get_seq_names(tmp_path, prefix_char="A", dat_ext="nx+h5")
    assert result[0]["data_name"] == "A261219102.nx+h5"


def test_prefix_is_matched_literally(tmp_path, fixed_date):
    (tmp_path / "A261219101.hdf5").touch()
    (tmp_path / ".261219100.hdf5").touch()

    assert fs.get_next_file_num_in_seq(tmp_path, prefix_char=".") == 261219101


def test_missing_directory_raises_explicit_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        fs.get_next_file_num_in_seq(tmp_path / "missing")


def test_master_generates_single_file_and_respects_existing_thumbnail(tmp_path, fixed_date):
    (tmp_path / "A261219100.hdf5.tmp").touch()
    (tmp_path / "A261219101.jpg").touch()
    (tmp_path / "A261219999.hdf5.bak").touch()
    (tmp_path / "notes").mkdir()

    result = fs.master_get_seq_names(tmp_path, prefix_char="A")

    assert result == {
        0: {
            "data_dir": tmp_path,
            "thumb_name": "A261219102",
            "prefix": "A261219102",
            "data_ext": "hdf5",
            "stack_dir": os.path.join(tmp_path, "A261219102"),
            "data_name": "A261219102.hdf5",
            "thumb_ext": "jpg",
            "stack_flbl": "A261219102.hdf5 img/1",
        }
    }


def test_master_creates_missing_directory(tmp_path, fixed_date):
    path = tmp_path / "new" / "data"

    result = fs.master_get_seq_names(path, prefix_char="A")

    assert path.is_dir()
    assert result[0]["data_name"] == "A261219000.hdf5"


def test_master_uses_literal_custom_thumbnail_extension(tmp_path, fixed_date):
    (tmp_path / "A261219100.j+pg").touch()
    (tmp_path / "A261219999.jxpg").touch()

    result = fs.master_get_seq_names(tmp_path, prefix_char="A", thumb_ext="j+pg")

    assert result[0]["data_name"] == "A261219101.hdf5"
    assert result[0]["thumb_ext"] == "j+pg"


def test_repeated_generation_after_creating_outputs_never_reuses_names(tmp_path, fixed_date):
    (tmp_path / "random data").mkdir()
    (tmp_path / "A261219999.hdf5.old").touch()
    generated = []
    for i in range(10):
        names = fs.master_get_seq_names(tmp_path, prefix_char="A")[0]
        assert names["data_name"] not in generated
        assert not (tmp_path / names["data_name"]).exists()
        assert not (tmp_path / names["prefix"]).exists()
        generated.append(names["data_name"])
        if i % 2:
            (tmp_path / names["prefix"]).mkdir()
        else:
            (tmp_path / (names["data_name"] + ".tmp")).touch()

    assert generated == [f"A261219{i:03d}.hdf5" for i in range(10)]


def test_master_generates_distinct_paths_for_multiple_files(tmp_path, fixed_date):
    (tmp_path / "A261219100.hdf5").touch()
    (tmp_path / "A261219101.hdf5.err").touch()

    result = fs.master_get_seq_names(tmp_path, prefix_char="A", num_desired_datafiles=3)

    assert [result[i]["data_name"] for i in range(3)] == [
        "A261219102.hdf5", "A261219103.hdf5", "A261219104.hdf5"
    ]
    for i in range(3):
        prefix = f"A26121910{i + 2}"
        assert result[i]["prefix"] == prefix
        assert result[i]["thumb_name"] == prefix
        assert result[i]["stack_dir"] == os.path.join(tmp_path, prefix)
        assert result[i]["stack_flbl"] == f"{prefix}.hdf5 img/{i + 1}"


def test_master_generates_new_stack_with_one_data_file(tmp_path, fixed_date):
    (tmp_path / "A261219100.hdf5").touch()

    result = fs.master_get_seq_names(
        tmp_path, prefix_char="A", new_stack_dir=True, num_desired_datafiles=3
    )

    assert [result[i]["thumb_name"] for i in range(3)] == [
        "A261219101_000", "A261219101_001", "A261219101_002"
    ]
    for i in range(3):
        assert result[i]["data_name"] == "A261219101.hdf5"
        assert result[i]["stack_dir"] == os.path.join(tmp_path, "A261219101")
        assert result[i]["stack_flbl"] == f"A261219101.hdf5 img/{i + 1}"


def test_existing_stack_thumbnails_skip_gaps_and_unrelated_names(tmp_path, fixed_date):
    path = tmp_path / "A261219101"
    path.mkdir()
    for name in (
        "A261219101_000.jpg", "A261219101_002.jpg", "A261219101_999.jpg.bak",
        "A261219101_900Xjpg", "A261219102_999.jpg", "random.jpg",
    ):
        (path / name).touch()
    (path / "A261219101_003.jpg").mkdir()

    result = fs.master_get_seq_names(
        path, prefix_char="A", stack_dir=True, num_desired_datafiles=2
    )

    assert [result[i]["thumb_name"] for i in range(2)] == [
        "A261219101_004", "A261219101_005"
    ]
    assert all(result[i]["data_name"] == "A261219101.hdf5" for i in range(2))


def test_empty_existing_stack_starts_thumbnail_sequence_at_zero(tmp_path, fixed_date):
    path = tmp_path / "A261219101"
    path.mkdir()
    (path / "unrelated.jpg").touch()

    result = fs.master_get_seq_names(path, prefix_char="A", stack_dir=True)

    assert result[0]["thumb_name"] == "A261219101_000"


def test_stack_thumbnail_uses_literal_custom_extension(tmp_path):
    path = tmp_path / "A261219101"
    path.mkdir()
    (path / "A261219101_002.j+pg").touch()
    (path / "A261219101_999.jxpg").touch()

    assert fs.get_next_stack_thumbnail_seq_name(path, "A", "j+pg") == "A261219101_003"


def test_dangling_symlink_reserves_output_path(tmp_path):
    link = tmp_path / "A261219101.hdf5"
    try:
        link.symlink_to(tmp_path / "missing")
    except (OSError, NotImplementedError):
        pytest.skip("Symlinks are unavailable")

    assert fs.get_next_file_num_in_seq(tmp_path) == 261219102


def test_zmq_backend_preserves_placeholder_names_without_creating_directory(tmp_path):
    path = tmp_path / "not-created"
    result = fs.master_get_seq_names(
        path, prefix_char="A", dev_backend="zmq", num_desired_datafiles=2
    )

    assert not path.exists()
    assert [result[i]["data_name"] for i in range(2)] == [
        PLACEHOLDER_FILENAME, PLACEHOLDER_FILENAME
    ]
    assert [result[i]["thumb_name"] for i in range(2)] == [
        f"{PLACEHOLDER_FILENAME}_000", f"{PLACEHOLDER_FILENAME}_001"
    ]
