from zsfm.filesystem import (
    copy_path, delete_path, list_entries, move_path, rename_path,
)


def test_list_entries_hides_dotfiles_by_default(tmp_path):
    (tmp_path / "visible.txt").write_text("hello")
    (tmp_path / ".hidden").write_text("secret")
    assert [p.name for p in list_entries(tmp_path)] == ["visible.txt"]
    assert {p.name for p in list_entries(tmp_path, show_hidden=True)} == {"visible.txt", ".hidden"}


def test_copy_file(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("hello")
    destination = tmp_path / "copy.txt"
    copy_path(source, destination)
    assert destination.read_text() == "hello"


def test_move_file(tmp_path):
    source = tmp_path / "source.txt"
    source.write_text("hello")
    destination = tmp_path / "moved.txt"
    move_path(source, destination)
    assert not source.exists()
    assert destination.read_text() == "hello"


def test_rename_file(tmp_path):
    source = tmp_path / "old.txt"
    source.write_text("hello")
    result = rename_path(source, "new.txt")
    assert result.name == "new.txt"
    assert result.exists()


def test_delete_file(tmp_path):
    target = tmp_path / "remove.txt"
    target.write_text("hello")
    delete_path(target)
    assert not target.exists()


def test_copy_refuses_to_overwrite(tmp_path):
    source = tmp_path / "source.txt"
    destination = tmp_path / "destination.txt"
    source.write_text("source")
    destination.write_text("destination")
    try:
        copy_path(source, destination)
        assert False, "Expected FileExistsError"
    except FileExistsError:
        pass
