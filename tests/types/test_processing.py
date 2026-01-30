"""Unit types for the downmixer.types.processing module."""

from pathlib import Path

import pytest

from downmixer.file_tools import Codec, Container
from downmixer.matching import MatchQuality
from downmixer.types.library import Album, Artist, Song
from downmixer.types.processing import LocalFile


class TestLocalFile:
    """Tests for the LocalFile dataclass."""

    @pytest.fixture
    def source_song(self) -> Song:
        """Create a source song for testing."""
        artist = Artist(name="Test Artist", id="artist1")
        album = Album(name="Test Album", artists=[artist])
        return Song(
            name="Test Song",
            artists=[artist],
            duration=180.0,
            album=album,
            id="source_song",
        )

    @pytest.fixture
    def original_song(self) -> Song:
        """Create an original song for testing (the song we're trying to match)."""
        artist = Artist(name="Test Artist", id="artist1")
        album = Album(name="Test Album", artists=[artist])
        return Song(
            name="Test Song",
            artists=[artist],
            duration=180.0,
            album=album,
            id="original_song",
        )

    @pytest.fixture
    def different_source_song(self) -> Song:
        """Create a different source song for testing lower match scores."""
        artist = Artist(name="Different Artist", id="artist2")
        album = Album(name="Different Album", artists=[artist])
        return Song(
            name="Different Song",
            artists=[artist],
            duration=300.0,
            album=album,
            id="different_song",
        )

    def test_local_file_creation(self, source_song: Song, original_song: Song):
        """Test basic LocalFile creation."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.mp4"),
            codec=Codec.AAC_LC,
            container=Container.MP4,
        )
        assert local_file.source == source_song
        assert local_file.original == original_song
        assert local_file.path == Path("/tmp/test.mp4")
        assert local_file.codec == Codec.AAC_LC
        assert local_file.container == Container.MP4

    def test_local_file_optional_fields(self, source_song: Song, original_song: Song):
        """Test LocalFile with optional fields."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.flac"),
            codec=Codec.FLAC,
            container=Container.FLAC,
            size=1024000,
            bitrate=320.0,
        )
        assert local_file.size == 1024000
        assert local_file.bitrate == 320.0

    def test_local_file_post_init_calculates_match(
        self, source_song: Song, original_song: Song
    ):
        """Test that __post_init__ calculates the match result."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        # Match should be calculated automatically
        assert local_file.match is not None
        assert local_file.match.method == "QRatio"

    def test_local_file_perfect_match(self, source_song: Song, original_song: Song):
        """Test LocalFile with identical source and original."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        # Same song should have perfect or great match
        assert local_file.match.quality in [MatchQuality.PERFECT, MatchQuality.GREAT]

    def test_local_file_low_match(
        self, different_source_song: Song, original_song: Song
    ):
        """Test LocalFile with different source and original."""
        local_file = LocalFile(
            source=different_source_song,
            original=original_song,
            path=Path("/tmp/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        # Different songs should have lower match quality
        assert local_file.match.quality in [MatchQuality.BAD, MatchQuality.MEDIOCRE]

    def test_local_file_different_codecs(self, source_song: Song, original_song: Song):
        """Test LocalFile with different audio codecs."""
        codec_container_pairs = [
            (Codec.AAC_LC, Container.MP4),
            (Codec.AAC_HE, Container.MP4),
            (Codec.OPUS, Container.OGG),
            (Codec.FLAC, Container.FLAC),
            (Codec.MP3, Container.MP3),
            (Codec.VORBIS, Container.OGG),
        ]
        for codec, container in codec_container_pairs:
            local_file = LocalFile(
                source=source_song,
                original=original_song,
                path=Path(f"/tmp/test.{container.value}"),
                codec=codec,
                container=container,
            )
            assert local_file.codec == codec
            assert local_file.container == container

    def test_local_file_path_types(self, source_song: Song, original_song: Song):
        """Test LocalFile accepts different path representations."""
        # Using Path object
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/music/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        assert isinstance(local_file.path, Path)
        assert local_file.path.name == "test.mp3"

    def test_local_file_size_none_default(self, source_song: Song, original_song: Song):
        """Test that size defaults to None."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        assert local_file.size is None

    def test_local_file_bitrate_none_default(
        self, source_song: Song, original_song: Song
    ):
        """Test that bitrate defaults to None."""
        local_file = LocalFile(
            source=source_song,
            original=original_song,
            path=Path("/tmp/test.mp3"),
            codec=Codec.MP3,
            container=Container.MP3,
        )
        assert local_file.bitrate is None


class TestCodec:
    """Tests for the Codec enum."""

    def test_codecs_exist(self):
        """Test that all expected codecs exist."""
        assert Codec.AAC_HE
        assert Codec.AAC_LC
        assert Codec.OPUS
        assert Codec.FLAC
        assert Codec.MP3
        assert Codec.VORBIS

    def test_codecs_unique_values(self):
        """Test that all codecs have unique values."""
        values = [codec.value for codec in Codec]
        assert len(values) == len(set(values))


class TestContainer:
    """Tests for the Container enum."""

    def test_containers_exist(self):
        """Test that all expected containers exist."""
        assert Container.FLAC
        assert Container.MP3
        assert Container.OGG
        assert Container.MP4
        assert Container.WAV
        assert Container.OPUS
        assert Container.WEBM

    def test_containers_unique_values(self):
        """Test that all containers have unique values."""
        values = [c.value for c in Container]
        assert len(values) == len(set(values))
