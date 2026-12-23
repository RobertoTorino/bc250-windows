# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the Benchmark page can run: how each is started, how its own benchmark is reached with keys, where it writes its
results, and the settings agreed for it (owner, 17-12-2026). The values were read from each game after the owner set
1920 x 1080, the High preset, VSync off, ray tracing off and no upscaling, and DirectX 12 where the game asks. They are
the same values as BC-250 Game Benchmark's on Bazzite, so both systems run with the same settings (owner, 17-12-2026).

A key step's name is a key of keys.CODES or POINTER. POINTER is the pointer to the lower right corner, where it covers
nothing and where a menu that follows the pointer starts from. A See step waits until a mark of screen.py is on screen,
so the next key goes in when the game takes it (owner, 21-12-2026). A Click step is for a menu that has no keys of its own, and an
If step is for a screen that does not always come."""

from __future__ import annotations

from dataclasses import dataclass, field

from .screen import (CYBERPUNK_GRAPHICS, CYBERPUNK_INTRO, CYBERPUNK_MENU, CYBERPUNK_QUESTION, CYBERPUNK_SETTINGS,
                     CYBERPUNK_TITLE, FC6_MENU, FC6_OPTIONS, FC6_OVERLAY, FC6_POPUP, FC6_QUIT, FC6_RESULTS, FC6_RUNNING,
                     FC6_WELCOME, SOTTR_BENCHMARK, SOTTR_CREDITS, SOTTR_LIST, SOTTR_OPTIONS, SOTTR_QUIT,
                     SOTTR_RESULTS, SOTTR_THANKS, Mark)

POINTER = "pointer"


@dataclass(frozen=True)
class See:
    """Until *mark* is on screen, *wait* s at most, and *then* s more before the next key: a screen that has just come
    can let a key pass. While it is not there, *press* is pressed after each look, *times* times, and a screen with *skip* gets
    *skip_key*, also when that screen lies over the mark's. *other* counts as the mark too: a chosen row of a menu looks
    different, so a menu has a mark on two rows (21-12-2026: it came up with Quit Game chosen, and was not seen)."""
    mark: Mark
    wait: float
    then: float = 1.0
    press: str = ""
    times: int = 1
    skip: Mark | None = None
    skip_key: str = "space"
    other: Mark | None = None


@dataclass(frozen=True)
class Click:
    """A click at *x*, *y* of a screen of 1920 x 1080, and *wait* s after it."""
    x: int
    y: int
    wait: float


@dataclass(frozen=True)
class If:
    """*steps*, only when *mark* comes on screen within *wait* s."""
    mark: Mark
    wait: float
    steps: tuple[Step, ...]


# A step to the benchmark: a key and the seconds to wait after it, a See, a Click or an If
Step = tuple[str, float] | See | Click | If


def flat(steps: tuple[Step, ...]) -> list[Step]:
    """The steps, with those of each If among them."""
    return [one for step in steps for one in ([step, *flat(step.steps)] if isinstance(step, If) else [step])]


@dataclass(frozen=True)
class Profile:
    title: str                          # as names.py gives it
    steam_id: int                       # its number in Steam; 0 for a game that does not start through it
    program: str                        # the game's own process
    window: str                         # the title of its windows, the launcher's too; a pattern
    documents: str                      # its folder in the Documents folder
    log: str                            # its log, in that folder; "" for a game without one
    registry: str                       # the key under HKEY_CURRENT_USER with its graphics settings, or ""
    values: dict[str, object] = field(repr=False)       # written there, or to settings, before a series
    checked: dict[str, str] = field(default_factory=dict, repr=False)    # the results file's, as values gives them
    gog: str = ""                       # its number at GOG: a game GOG installed starts without a launcher
    arguments: tuple[str, ...] = ()     # what GOG's starts with, beside GOG's own arguments for it
    ubisoft: str = ""                   # its number at Ubisoft Connect, which has to start it
    settings: str = ""                  # its settings file in the home folder, of "group/name": value; instead of registry.
    #                                     An .xml is in documents, of "element/attribute": value
    results: str = ""                   # its folder in documents with a folder per run; instead of the log's lines
    report: str = "summary.json"        # the file in that folder which ends a run
    running: Mark | None = None         # on screen while a run goes on, for a game whose folder comes when the run ends
    recorded: bool = False              # the game keeps no frame times, so PresentMon records them
    desktop: str = ""                   # what the game's log says of the desktop
    launcher: tuple[Step, ...] = ()     # from the launcher to the game
    menu_wait: float = 0                # s from the launcher to the main menu
    to_benchmark: tuple[Step, ...] = ()  # from the main menu to the benchmark's start
    again: tuple[Step, ...] = ()        # from the results to the next run
    quit: tuple[Step, ...] = ()         # from the results to the end of the game
    started: str = ""                   # the log's line when a run starts
    stopped: str = ""                   # and when it ends
    shown: str = ""                     # its first line once the results are on screen: keys before it are lost
    by_hand: tuple[str, ...] = ()       # how to start the first run by hand, a step each; <b> on what to press or choose
    by_hand_again: tuple[str, ...] = () # and a later run: the game stands on the results of the one before
    settle: float = 0                   # s on the results screen before a key; 0 is the series' own


_CLICK = "Click once on an empty spot in the game."       # the keys go to it, and no row of a menu is chosen

SOTTR_VALUES = {
    "AA": 2,
    "AAPrevious": 2,
    "AmbientOcclusionQuality": 1,
    "AnselCaptureLatency": 1,
    "AnselCaptureSettle": 0,
    "AspectRatio": 0,
    "AsyncCompute": 1,
    "Bloom": 1,
    "CAS": 0,
    "CheckerBoard": 0,
    "DefaultMaxNitsSet": 0,
    "DLSS": 3,
    "DLSS Previous": 3,
    "DOFQuality": 1,
    "EnableDX12": 1,
    "ExclusiveFullscreen": 0,
    "ForceAnsel": 0,
    "ForceHalfRefreshRate": 0,
    "FOVCorrection": 1000,
    "Fullscreen": 1,
    "FullscreenHeight": 1080,
    "FullscreenWidth": 1920,
    "HDR": 0,
    "HDRContrast": 1065353216,
    "HDRScale": 1000,
    "HighPrecisionRT": 1,
    "IsBezelCorrected": 0,
    "LensFlares": 1,
    "LevelOfDetail": 2,
    "MaxMultiGPUCount": 4,
    "Monitor": 0,
    "MotionBlur": 1,
    "MultiMonitorEnabled": 0,
    "NormalizedGammaDecodingPower": 500,
    "RayTracing": 0,
    "RefreshRate": 60,
    "ResolutionModifier": 1000,
    "RTDenoiseMethod": 0,
    "ScreenEffects": 1,
    "ScreenSpaceContactShadows": 0,
    "ScreenSpaceReflections": 1,
    "ShadowQuality": 2,
    "SpecularReflectionQuality": 0,
    "StereoNearSeparationMultiplier": 350,
    "StereoPopOut": 5000,
    "Stereoscopic3DMode": 0,
    "StereoSeparation": 22,
    "Tessellation": 1,
    "TextureFiltering": 2,
    "TextureQuality": 2,
    "TressFX": 1,
    "UserWindowHeight": 810,
    "UserWindowWidth": 1440,
    "VolumetricLighting": 1,
    "VSync": 0,
    "WindowHeight": 810,
    "WindowLeft": 240,
    "WindowMaximized": 0,
    "WindowTop": 135,
    "WindowWidth": 1440,
    "XESS": 0,
    "XESS Previous": 0,
}

# What the results file says of each value that matters for the speed, as it said it after the owner set them. Window places, stereo 3D and the values a menu
# keeps as "Previous" are left out: they change nothing in full screen, and StereoSeparation differs by run.
SOTTR_CHECKED = {
    "Fullscreen": "true",
    "ExclusiveFullscreen": "false",
    "CheckerBoard": "false",
    "FullscreenWidth": "1920",
    "FullscreenHeight": "1080",
    "RefreshRate": "60",
    "ForceHalfRefreshRate": "false",
    "VSync": "false",
    "HighPrecisionRT": "true",
    "FOVCorrection": "1.000000",
    "ResolutionModifier": "1000",
    "TextureQuality": "2",
    "TextureFiltering": "2",
    "ShadowQuality": "2",
    "DOFQuality": "1",
    "MotionBlur": "true",
    "AmbientOcclusionQuality": "1",
    "Bloom": "true",
    "LevelOfDetail": "2",
    "Tessellation": "true",
    "LensFlares": "true",
    "ScreenEffects": "true",
    "ScreenSpaceReflections": "true",
    "HairQuality": "1",
    "AA": "2",
    "SpecularReflectionQuality": "0",
    "ScreenSpaceContactShadows": "0",
    "VolumetricLighting": "true",
    "EnableDX12": "true",
    "AsyncCompute": "true",
    "RayTracing": "0",
    "RTDenoiseMethod": "0",
    "XESS": "0",
    "CAS": "false",
    "HDR": "false",
    "Stereoscopic3DMode": "0",
}

SOTTR = Profile(
    title="Shadow of the Tomb Raider",
    steam_id=750920,
    program="SOTTR.exe",
    window="Shadow of the Tomb Raider",
    documents="Shadow of the Tomb Raider",
    log="Shadow of the Tomb Raider.log",
    registry=r"Software\Eidos Montreal\Shadow of the Tomb Raider\Graphics",
    values=SOTTR_VALUES,
    checked=SOTTR_CHECKED,
    gog="1356518037",
    desktop="Resolution: 1920 x 1080, Refresh rate: 60hz",
    launcher=(("enter", 1.0),),                         # Play is chosen when the launcher opens
    menu_wait=20,                                       # its intro; the menu came 25 s after the launcher, 21-12-2026
    # Every screen is waited for (21-12-2026: on timers the first key came 50 s after the menu could take it). Up goes on
    # until Options is the chosen row, so a key that is lost while the game stands still does no harm: after a Mesa
    # update it did so for 23 s at the main menu (17-12-2026). The menu wraps, and a save adds rows at its top.
    to_benchmark=(See(SOTTR_CREDITS, 180, skip=SOTTR_THANKS, skip_key="enter", other=SOTTR_QUIT),
                  See(SOTTR_OPTIONS, 60, press="up"),
                  ("enter", 0.5), See(SOTTR_LIST, 15),
                  ("down", 0.6), ("down", 0.6), ("down", 0.6), ("enter", 0.5),  # Display and Graphics
                  See(SOTTR_BENCHMARK, 30, then=2.0), ("r", 1.0)),
    again=(See(SOTTR_RESULTS, 30), ("r", 1.0)),         # the results screen has Run benchmark too
    shown="[Validate Settings]",                        # 14 s after the stop on the Bazzite board, 17-12-2026
    by_hand=(_CLICK, "Press <b>Esc</b> until the main menu shows.",
             "Choose <b>Options</b>, then <b>Display and Graphics</b>, and press <b>R</b>."),
    by_hand_again=(_CLICK, "Do you see <b>Results</b> at the top right? Press <b>R</b>. You are done.",
                   "Something else? Press <b>Esc</b> until the main menu shows. Choose <b>Options</b>, then "
                   "<b>Display and Graphics</b>, and press <b>R</b>."),
    quit=(("esc", 2.5), ("esc", 2.5), ("esc", 2.5),     # the results, Display and Graphics, Options
          ("down", 0.6), ("down", 0.6), ("enter", 2.5),  # Options stays chosen, Quit Game is two down
          ("enter", 1.0)),                              # Yes
    started="[Benchmark] Benchmark started.",
    stopped="[Benchmark] Benchmark stopped.",
)

# Cyberpunk 2077 from GOG. Its settings are the High preset with Resolution Scaling Off, so the game calls them Custom.
# What the game finds out itself (its *_UNSUPPORTED) and the monitor are left out. The Windows board's UserSettings.json
# held each of these values already on 18-12-2026, and the game is the same build as on Bazzite (Cyberpunk2077.exe 2.51).
CYBERPUNK_VALUES = {
    "/graphics/presets/QuickPresets": "Custom",
    "/graphics/presets/ResolutionScaling": "Off",
    "/graphics/presets/DLSS_BackendPreset": "Transformer2",
    "/graphics/presets/DLSS": "Auto",
    "/graphics/presets/DLSS_NewSharpness": 0.0,
    "/graphics/presets/DLAA_NewSharpness": 0.0,
    "/graphics/presets/DLSS_D": False,
    "/graphics/presets/FSR2": "Quality",
    "/graphics/presets/FSR2_Sharpness": 0.5,
    "/graphics/presets/FSR3": "Auto",
    "/graphics/presets/FSR4": "Auto",
    "/graphics/presets/FSR3_Sharpness": 0.5,
    "/graphics/presets/FSR4_Sharpness": 0.0,
    "/graphics/presets/FSR4_FrameGeneration": False,
    "/graphics/presets/FSR3_FrameGeneration": False,
    "/graphics/presets/XESS": "Auto",
    "/graphics/presets/XESS_Sharpness": 0.5,
    "/graphics/presets/XESS_FrameGeneration": False,
    "/graphics/presets/DynamicResolutionScaling": False,
    "/graphics/presets/DRS_TargetFPS": 30,
    "/graphics/presets/DRS_MinResolution": 65,
    "/graphics/presets/DRS_MaxResolution": 85,
    "/graphics/presets/FrameGeneration": "Off",
    "/graphics/presets/DLSS_MultiFrameGeneration": "",
    "/graphics/presets/DLSS_DynamicMultiFrameGeneration_TargetFPS": "",
    "/graphics/presets/DLSSFrameGen": False,
    "/graphics/presets/TextureQuality": "High",
    "/graphics/raytracing/RayTracing": False,
    "/graphics/raytracing/RayTracedReflections": False,
    "/graphics/raytracing/RayTracedSunShadows": False,
    "/graphics/raytracing/RayTracedLocalShadows": False,
    "/graphics/raytracing/RayTracedLighting": "Off",
    "/graphics/raytracing/RayTracedPathTracing": False,
    "/graphics/raytracing/RayTracedPathTracingForPhotoMode": False,
    "/video/display/VSync": "UI-Settings-Video-QualitySetting-Off",
    "/video/display/MaximumFPS_OnOff": False,
    "/video/display/WindowMode": "Fullscreen",
    "/video/display/Resolution": "1920x1080",
    "/graphics/advanced/ContactShadows": True,
    "/graphics/advanced/FacialTangentUpdates": True,
    "/graphics/advanced/Anisotropy": 16,
    "/graphics/advanced/ShadowMeshQuality": "High",
    "/graphics/advanced/LocalShadowsQuality": "High",
    "/graphics/advanced/CascadedShadowsRange": "High",
    "/graphics/advanced/CascadedShadowsResolution": "High",
    "/graphics/advanced/DistantShadowsResolution": "High",
    "/graphics/advanced/VolumetricFogResolution": "High",
    "/graphics/advanced/VolumetricCloudsQuality": "High",
    "/graphics/advanced/MaxDynamicDecals": "High",
    "/graphics/advanced/ScreenSpaceReflectionsQuality": "High",
    "/graphics/advanced/SubsurfaceScatteringQuality": "High",
    "/graphics/advanced/AmbientOcclusion": "High",
    "/graphics/advanced/ColorPrecision": "High",
    "/graphics/advanced/GlobaIlluminationRange": "High",
    "/graphics/advanced/MirrorQuality": "High",
    "/graphics/advanced/LODPreset": "High",
    "/graphics/advanced/AntiAliasing": "",
    "/graphics/performance/CrowdDensity": "Medium",
    "/graphics/basic/FieldOfView": 80.0,
    "/graphics/basic/FilmGrain": True,
    "/graphics/basic/ChromaticAberration": False,
    "/graphics/basic/DepthOfField": True,
    "/graphics/basic/LensFlares": True,
    "/graphics/basic/MotionBlur": "High",
    "/graphics/basic/Vignette": True,
    # English, so the app knows the game's screens by their words (20-12-2026: its subtitles had become Turkish unseen)
    "/language/VoiceOver": "en-us",
    "/language/Subtitles": "en-us",
    "/language/OnScreen": "en-us",
}

# What its summary.json says of the values that matter for the speed, as the owner's run said it on 17-12-2026
CYBERPUNK_CHECKED = {
    "renderWidth": "1920",
    "renderHeight": "1080",
    "windowMode": "2",
    "verticalSync": "false",
    "fpsClamp": "-1",
    "textureQualityPresetLocalizedName": "UI-Settings-Video-QualitySetting-High",
    "upscalingType": "0",
    "frameGenerationType": "0",
    "DLSSEnabled": "false",
    "FSR2Enabled": "false",
    "FSR3Enabled": "false",
    "FSR4Enabled": "false",
    "XeSSEnabled": "false",
    "DRSEnabled": "false",
    "rayTracingEnabled": "false",
    "rayTracedPathTracingEnabled": "false",
}

# The main menu starts from the pointer in the corner: Down is Mods, and Up from there Settings (owner, 18-12-2026).
# Settings opens on Sound after a start and on the tab of the last time after that; 3 is the tab to the right: Sound,
# Controls, Gameplay, Graphics, Video, Language, Interface, Key Bindings, Accessibility, Utilities. B on Graphics runs the
# benchmark, Enter confirms. Every screen on the way is waited for (21-12-2026): on timers the first keys were lost, sent
# 35, 42 and 50 s after the window (20-12-2026), and so was Space while the game still loaded (19-12-2026).
_MENU = See(CYBERPUNK_MENU, 30)
_TO_SETTINGS = (("down", 1.0), ("up", 1.0), ("enter", 0.5), See(CYBERPUNK_SETTINGS, 15),
                See(CYBERPUNK_GRAPHICS, 15, press="3"))
_RUN = (("b", 0.5), See(CYBERPUNK_QUESTION, 10), ("enter", 3.0))
# The intro video plays by itself up to the title screen, about 40 s; Space skips it
_TO_MENU = (See(CYBERPUNK_TITLE, 180, skip=CYBERPUNK_INTRO), ("space", 0.5), _MENU)
# Between two runs: the results are on screen with summary.json; Esc asks whether to leave, Enter leaves for the title
_BACK = (("esc", 2.0), ("enter", 1.0), See(CYBERPUNK_TITLE, 90), ("space", 0.5), _MENU)

CYBERPUNK = Profile(
    title="Cyberpunk 2077",
    steam_id=1091500,
    program="Cyberpunk2077.exe",
    window="^Cyberpunk 2077",                           # REDEngineErrorReporter's has it too, further on in its title
    documents="CD Projekt Red/Cyberpunk 2077",
    log="",
    registry="",
    values=CYBERPUNK_VALUES,
    checked=CYBERPUNK_CHECKED,
    gog="1423049311",
    arguments=("--launcher-skip",),
    settings="AppData/Local/CD Projekt Red/Cyberpunk 2077/UserSettings.json",
    results="benchmarkResults",
    menu_wait=0,                                        # its own launcher is skipped
    settle=8,                                           # the results screen comes with summary.json
    to_benchmark=(*_TO_MENU, *_TO_SETTINGS, *_RUN),
    again=(*_BACK, *_TO_SETTINGS, *_RUN),
    by_hand=(_CLICK, "Do you see the title screen? Press <b>Space</b>.",
             "In the main menu, choose <b>Settings</b>, then <b>Graphics</b>. Press <b>B</b>, then <b>Enter</b>."),
    by_hand_again=(_CLICK, "Do you see the results of a run? Press <b>Esc</b>, then <b>Enter</b>.",
                   "Do you see the title screen? Press <b>Space</b>.",
                   "In the main menu, choose <b>Settings</b>, then <b>Graphics</b>. Press <b>B</b>, then <b>Enter</b>."),
    # From the main menu Down is Mods, then Credits and Quit Game, which quits at once: a second Enter would land in the
    # window behind it (19-12-2026).
    quit=(*_BACK, ("down", 1.0), ("down", 1.0), ("down", 1.0), ("enter", 2.0)),
)

# Far Cry 6 from Ubisoft Connect, which has to run beside it. The free trial has the benchmark too, and is the one that is known.
# The values are the High preset as the game wrote it on 23-12-2026, and Resolution Scale 2.0 (owner, 23-12-2026): at 1.0 the
# processor was the limit and the GPU ran at 1050 to 1300 MHz. At 2.0 the GPU is 95 to 100% busy at 1800 MHz.
FC6_VALUES = {
    "RenderProfile/VideoModeProfile": "1",
    "RenderProfile/AntiAliasingMode": "2",
    "RenderProfile/MotionBlur": "1",
    "RenderProfile/Quality": "high",
    "RenderProfile/VSyncPreset": "off",
    "RenderProfile/FOV": "75",
    "RenderProfile/FrameRateLockEnabled": "0",
    "RenderProfile/ResolutionScale": "2",
    "RenderProfile/DynamicResolutionEnabled": "0",
    "RenderProfile/HDTexturesEnabled": "0",
    "RenderProfile/DxrReflections": "0",
    "RenderProfile/DxrShadows": "0",
    "RenderProfile/VrsParticleBufferEnabled": "0",
    "VideoModeProfileFullscreen/windowMode": "0",
    "VideoModeProfileFullscreen/width": "1920",
    "VideoModeProfileFullscreen/height": "1080",
    "VideoModeProfileFullscreen/hdr": "0",
    "VideoModeProfileFullscreen/refreshRateNumerator": "148500000",
    "VideoModeProfileFullscreen/refreshRateDenominator": "2475000",
    "ResolutionConfig/FidelityFxSuperResolutionEnabled": "0",
    "ResolutionConfig/FidelityFxCASEnabled": "0",
    # English, so the app knows the game's screens by their words
    "ProfileSpecificGameProfile/UILanguage": "0",
}

# What its report says of the values that matter for the speed
FC6_CHECKED = {
    "Window Mode": "Fullscreen",
    "Display Resolution": "1920 x 1080",
    "Refresh Rate": "60",
    "Graphics Quality": "High",
    "Texture Filtering": "High",
    "Shadows": "High",
    "Geometry and Vegetation": "High",
    "Environment": "High",
    "Water": "High",
    "Terrain": "High",
    "Volumetric Fog": "High",
    "Anti-Aliasing": "TAA",
    "V-SYNC": "OFF",
    "Framerate Lock": "OFF",
    "Resolution Scale": "2.00",
}

# Ubisoft Connect's message that the GPU driver is old lies over the game's frame rates at every start. A click on it does
# nothing: Shift and F2 opens Ubisoft Connect over the game, and then the message has a cross (owner, 23-12-2026).
_NO_POPUP = If(FC6_POPUP, 6, (("shift+f2", 0.5), See(FC6_OVERLAY, 15), Click(1849, 75, 1.5), ("shift+f2", 1.5),
                              See(FC6_MENU, 15)))
_TO_RUN = (Click(395, 992, 1.0), See(FC6_RUNNING, 120, then=0))      # Benchmark, the last row of Options. It loads for 25 s
_TO_OPTIONS = (See(FC6_RESULTS, 30), ("esc", 1.0), See(FC6_OPTIONS, 60))

FARCRY6 = Profile(
    title="Far Cry 6",
    steam_id=0,
    program="FarCry6Trial.exe",
    window="^FarCry.{0,2}6",
    documents="My Games/Far Cry 6",
    log="",
    registry="",
    values=FC6_VALUES,
    checked=FC6_CHECKED,
    ubisoft="61402",
    settings="gamerprofile.xml",
    results="benchmarks",
    report="result.html",
    running=FC6_RUNNING,
    recorded=True,
    menu_wait=25,                                       # its splash and first screens take no keys
    settle=2,
    # Space twice skips the film: the first only shows that Space skips it (owner, 23-12-2026)
    to_benchmark=(See(FC6_MENU, 240, press="space", times=2, skip=FC6_WELCOME, skip_key="esc"), _NO_POPUP,
                  Click(330, 513, 0.5), See(FC6_OPTIONS, 20), *_TO_RUN),
    again=(*_TO_OPTIONS, *_TO_RUN),
    by_hand=(_CLICK, "Press <b>Esc</b> until the main menu shows.",
             "Choose <b>Options</b>, then <b>Benchmark</b>, the last row."),
    by_hand_again=(_CLICK, "Do you see the results of a run? Press <b>Esc</b>.",
                   "In <b>Options</b>, choose <b>Benchmark</b>, the last row."),
    quit=(*_TO_OPTIONS, ("esc", 1.0), See(FC6_MENU, 20), Click(330, 581, 0.5), See(FC6_QUIT, 10), ("space", 1.0)),
)

PROFILES = (SOTTR, CYBERPUNK, FARCRY6)


def for_title(title: str) -> Profile | None:
    return next((profile for profile in PROFILES if profile.title.lower() == title.lower()), None)
