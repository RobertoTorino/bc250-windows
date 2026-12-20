# SPDX-License-Identifier: GPL-3.0-or-later
"""The games the Benchmark page can run: how each is started, how its own benchmark is reached with keys, where it writes its
results, and the settings agreed for it (owner, 17-12-2026). The values were read from each game after the owner set
1920 x 1080, the High preset, VSync off, ray tracing off and no upscaling, and DirectX 12 where the game asks. They are
the same values as BC-250 Game Benchmark's on Bazzite, so both systems run with the same settings (owner, 17-12-2026).

A key step's name is a key of keys.CODES, POINTER or LOADED. POINTER is the pointer to the lower right corner, where it
covers nothing and where a menu that follows the pointer starts from. LOADED waits until the game has loaded, which the
GPU's load shows; its seconds are the wait when the load does not show it."""

from __future__ import annotations

from dataclasses import dataclass, field

# A step to the benchmark: a key, and the seconds to wait after it
Step = tuple[str, float]
POINTER = "pointer"
LOADED = "loaded"


@dataclass(frozen=True)
class Profile:
    title: str                          # as names.py gives it
    steam_id: int                       # its number in Steam
    program: str                        # the game's own process
    window: str                         # the title of its windows, the launcher's too; a pattern
    documents: str                      # its folder in the Documents folder
    log: str                            # its log, in that folder; "" for a game without one
    registry: str                       # the key under HKEY_CURRENT_USER with its graphics settings, or ""
    values: dict[str, object] = field(repr=False)       # written there, or to settings, before a series
    checked: dict[str, str] = field(default_factory=dict, repr=False)    # the results file's, as values gives them
    gog: str = ""                       # its number at GOG: a game GOG installed starts without a launcher
    arguments: tuple[str, ...] = ()     # what GOG's starts with, beside GOG's own arguments for it
    settings: str = ""                  # its settings file in the home folder, of "group/name": value; instead of registry
    results: str = ""                   # its folder in documents with a folder per run; instead of the log's lines
    desktop: str = ""                   # what the game's log says of the desktop
    launcher: tuple[Step, ...] = ()     # from the launcher to the game
    menu_wait: float = 0                # s from the launcher to the main menu
    to_benchmark: tuple[Step, ...] = ()  # from the main menu to the benchmark's start
    again: tuple[Step, ...] = ()        # from the results to the next run
    quit: tuple[Step, ...] = ()         # from the results to the end of the game
    started: str = ""                   # the log's line when a run starts
    stopped: str = ""                   # and when it ends
    shown: str = ""                     # its first line once the results are on screen: keys before it are lost
    frozen: str = ""                    # the log's line after the game stood still: keys in that time are lost
    by_hand: str = ""                   # how to start the benchmark by hand, for the window that asks for it
    settle: float = 0                   # s on the results screen before a key; 0 is the series' own
    first_key: float = 0                # s from the game's window to the first key of to_benchmark; 0 is none
    later: tuple = ()                   # keys from the third run of a game session on; none: again's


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
    menu_wait=45,
    # The main menu wraps and starts on its top item. A save adds Continue and Load Game at the top
    # (17-12-2026), so the keys count from the bottom: Quit Game, Credits, Options.
    to_benchmark=(("up", 0.6), ("up", 0.6), ("up", 0.6), ("enter", 3.0),        # Options
                  ("down", 0.6), ("down", 0.6), ("down", 0.6), ("enter", 3.0),  # Display and Graphics
                  ("r", 1.0)),                                                  # Run benchmark
    again=(("r", 1.0),),                                # the results screen has Run benchmark too
    shown="[Validate Settings]",                        # 14 s after the stop on the Bazzite board, 17-12-2026
    frozen="Large tick time detected",                  # 23 s at the main menu after a Mesa update, 17-12-2026
    by_hand="Click in the game first. Press Esc until you see the main menu. Choose Options, then Display and Graphics, and press R. The "
            "series goes on by itself once the benchmark runs.",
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

# Settings opens on Sound after a start and on the tab of the last time after that; 3 is the tab to the right, 1 the
# one to the left: Sound, Controls, Gameplay, Graphics, Video, Language, Interface, Key Bindings, Accessibility,
# Utilities (owner, 18-12-2026).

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
    # The owner's keys on the Windows board, 18-12-2026: Enter skips the film, Space 5 s later the title screen, Down 5 s
    # after that, then Up, Enter, 3 three times, Left, Enter and Enter, 1 s apart. The first key was 37 s after the press on Start,
    # which was 28 s after the game's window with Steam open. With Steam closed the window came 10 s later, and the keys
    # were lost (19-12-2026). So the time counts from the window.
    # One Space was never enough: sent 35, 42 or 50 s after the window it started nothing, and the next round's Space did
    # (20-12-2026). On Bazzite the first Space skips the film and the second one leaves the title screen, so here too.
    first_key=30,
    to_benchmark=(("enter", 5.0), ("space", 15.0), ("space", 5.0),
                  ("down", 1.0), ("up", 1.0), ("enter", 1.0),
                  ("3", 1.0), ("3", 1.0), ("3", 1.0),
                  ("left", 1.0), ("enter", 1.0), ("enter", 0.0)),
    # The owner's keys and times after a run on the Windows board, 18-12-2026.
    # Settings opens on the tab of the last time, so after a run 3 once and Up twice reach the benchmark, and Enter
    # twice runs it, as in table 1 (owner, 18-12-2026).
    # Esc asks to go back to the main menu, Enter does, and the title screen waits for Space. With 15 s for the loading
    # screen, Space and every key after it were lost (19-12-2026, seen in pictures). So LOADED ends it, 35 s at most.
    again=(("esc", 5.0), ("enter", 1.0), (LOADED, 35.0), ("space", 5.0),
           ("down", 1.0), ("up", 1.0), ("enter", 1.0),
           ("3", 1.0), ("up", 1.0), ("up", 1.0), ("enter", 1.0), ("enter", 0.0)),
    # From the third run on, Settings opens on Video, where the second run left it, so no 3 (owner, 18-12-2026).
    later=(("esc", 5.0), ("enter", 1.0), (LOADED, 35.0), ("space", 5.0),
           ("down", 1.0), ("up", 1.0), ("enter", 1.0),
           ("up", 1.0), ("up", 1.0), ("enter", 1.0), ("enter", 0.0)),
    by_hand="Click in the game first. Press Esc until you see the main menu. Choose Settings, then Graphics, and press "
            "B. The series goes on by itself once the benchmark runs.",
    # Back to the main menu as after a run; there Down is Mods, then Credits and Quit Game, which quits at
    # once: a second Enter would land in the window behind it (19-12-2026).
    quit=(("esc", 5.0), ("enter", 1.0), (LOADED, 35.0), ("space", 5.0),
          ("down", 1.0), ("down", 1.0), ("down", 1.0), ("enter", 2.0)),
)

PROFILES = (SOTTR, CYBERPUNK)


def for_title(title: str) -> Profile | None:
    return next((profile for profile in PROFILES if profile.title.lower() == title.lower()), None)
