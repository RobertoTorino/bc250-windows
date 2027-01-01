<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# All tests (BC250 Windows Suite)

Every test of the suite, by test folder: the test file, the test, how many cases a parametrized test runs, the time it took when that was 0.1 s or more, and what it checks (its docstring's first sentence, else its name). `tools/all_tests.py` writes this page from the tests, and CI fails when it is not the list of the tests as they are. The cases and the times are of one local pytest run of each folder (`tools/all_tests.py --run`), without the container and package setup each CI job has first; a test added since has none yet.

4785 test functions (4785 cases counting the parametrized ones) in 46 test folders, and 46 installer tests.

## Summary

| Test folder | Files | Tests | Time |
|---|---|---|---|
| [apps/benchmark](#appsbenchmark) | 19 | 206 |  |
| [apps/bios](#appsbios) | 7 | 63 |  |
| [apps/bootloader](#appsbootloader) | 3 | 49 |  |
| [apps/cec](#appscec) | 4 | 22 |  |
| [apps/check](#appscheck) | 23 | 246 |  |
| [apps/clb](#appsclb) | 13 | 99 |  |
| [apps/compute](#appscompute) | 2 | 16 |  |
| [apps/consoles](#appsconsoles) | 24 | 232 |  |
| [apps/controller](#appscontroller) | 13 | 170 |  |
| [apps/cores](#appscores) | 11 | 138 |  |
| [apps/datstation](#appsdatstation) | 6 | 32 |  |
| [apps/driver](#appsdriver) | 8 | 50 |  |
| [apps/garbage](#appsgarbage) | 2 | 30 |  |
| [apps/kytyps5](#appskytyps5) | 7 | 68 |  |
| [apps/loader](#appsloader) | 4 | 50 |  |
| [apps/logwatch](#appslogwatch) | 12 | 145 |  |
| [apps/overlay](#appsoverlay) | 2 | 21 |  |
| [apps/password](#appspassword) | 3 | 24 |  |
| [apps/pcsx2](#appspcsx2) | 15 | 144 |  |
| [apps/ppsspp](#appsppsspp) | 13 | 101 |  |
| [apps/quickfix](#appsquickfix) | 8 | 61 |  |
| [apps/quiz](#appsquiz) | 5 | 37 |  |
| [apps/rpcs3](#appsrpcs3) | 12 | 118 |  |
| [apps/settings](#appssettings) | 3 | 63 |  |
| [apps/sftp](#appssftp) | 12 | 119 |  |
| [apps/shadps4](#appsshadps4) | 17 | 162 |  |
| [apps/ssd](#appsssd) | 5 | 46 |  |
| [apps/turing](#appsturing) | 8 | 89 |  |
| [apps/upscaler](#appsupscaler) | 8 | 81 |  |
| [apps/vita3k](#appsvita3k) | 11 | 90 |  |
| [apps/vram](#appsvram) | 3 | 18 |  |
| [apps/webcam](#appswebcam) | 11 | 108 |  |
| [apps/xenia](#appsxenia) | 9 | 84 |  |
| [core](#core) | 56 | 518 |  |
| [dev/dash](#devdash) | 7 | 64 |  |
| [dev/deps](#devdeps) | 6 | 130 |  |
| [dev/improvements](#devimprovements) | 3 | 40 |  |
| [dev/itests](#devitests) | 1 | 13 |  |
| [dev/nrt](#devnrt) | 5 | 156 |  |
| [dev/sounds](#devsounds) | 3 | 24 |  |
| [dev/studio](#devstudio) | 6 | 65 |  |
| [dev/text](#devtext) | 5 | 45 |  |
| [dev/textcheck](#devtextcheck) | 2 | 21 |  |
| [dev/website](#devwebsite) | 2 | 51 |  |
| [portal](#portal) | 23 | 295 |  |
| [tools](#tools) | 60 | 381 |  |
| **All** | | **4785** | **0 s** |

The pytest runs together take the time above. The rest of a local CI run is the setup of each job (a venv on Python 3.12 with the job's own packages, once per test folder) and the jobs that are not pytest: the installer tests, the repository's rules and the portal's zip. A push runs the jobs of what it changed, not all of them.

## Installer tests

`tools/installer-tests/`, one per app and the portal; CI runs the ones of what a push changed, side by side.

| Script | What it checks |
|---|---|
| `benchmark.ps1` | Exercise apps/benchmark/install.ps1. |
| `bios.ps1` | Exercise apps/bios/install.ps1. |
| `bootloader.ps1` | Exercise apps/bootloader/install.ps1. |
| `cec.ps1` | Exercise apps/cec/install.ps1. |
| `check.ps1` | Exercise apps/check/install.ps1. |
| `clb.ps1` | Exercise apps/clb/install.ps1. |
| `compute.ps1` | Exercise apps/compute/install.ps1. |
| `consoles.ps1` | Exercise apps/consoles/install.ps1. |
| `controller.ps1` | Exercise apps/controller/install.ps1. |
| `cores.ps1` | Exercise apps/cores/install.ps1. |
| `dash.ps1` | Exercise dev\dash\install.ps1, Nexus Dashboard for Windows. |
| `datstation.ps1` | Exercise apps/datstation/install.ps1. |
| `deps.ps1` | Exercise dev\deps\install.ps1, Nexus Dependencies for Windows. |
| `driver.ps1` | Exercise apps/driver/install.ps1. |
| `garbage.ps1` | Exercise apps/garbage/install.ps1. |
| `improvements.ps1` | Exercise dev\improvements\install.ps1, Nexus Improvements for Windows. |
| `itests.ps1` | Exercise dev\itests\install.ps1, Nexus Installer Tests. |
| `kytyps5.ps1` | Exercise apps/kytyps5/install.ps1. |
| `loader.ps1` | Exercise apps/loader/install.ps1. |
| `logwatch.ps1` | Exercise apps/logwatch/install.ps1. |
| `not-installed.ps1` | Every installer with --uninstall and with --uninstall --purge, on a computer where nothing of the suite is installed. |
| `nrt.ps1` | Exercise dev\nrt\install.ps1, Nexus Release Tool. |
| `overlay.ps1` | Exercise apps/overlay/install.ps1. |
| `password.ps1` | Exercise apps/password/install.ps1. |
| `pcsx2.ps1` | Exercise apps/pcsx2/install.ps1. |
| `portal.ps1` | Exercise portal/install.ps1 on Windows. |
| `ppsspp.ps1` | Exercise apps/ppsspp/install.ps1. |
| `quickfix.ps1` | Exercise apps/quickfix/install.ps1. |
| `quiz.ps1` | Exercise apps/quiz/install.ps1. |
| `release.ps1` | End to end from a release zip, as the portal installs an app. |
| `rpcs3.ps1` | Exercise apps/rpcs3/install.ps1. |
| `settings.ps1` | Exercise apps/settings/install.ps1. |
| `sftp.ps1` | Exercise apps/sftp/install.ps1. |
| `shadps4.ps1` | Exercise apps/shadps4/install.ps1. |
| `sounds.ps1` | Exercise dev\sounds\install.ps1, Nexus Sound Lab. |
| `ssd.ps1` | Exercise apps/ssd/install.ps1. |
| `studio.ps1` | Exercise dev\studio\install.ps1, Nexus Remix Studio. |
| `text.ps1` | Exercise dev\text\install.ps1, Nexus TTS. |
| `textcheck.ps1` | Exercise dev\textcheck\install.ps1, Nexus Text Check for Windows. |
| `turing.ps1` | Exercise apps/turing/install.ps1. |
| `upscaler.ps1` | Exercise apps/upscaler/install.ps1. |
| `vita3k.ps1` | Exercise apps/vita3k/install.ps1. |
| `vram.ps1` | Exercise apps/vram/install.ps1. |
| `webcam.ps1` | Exercise apps/webcam/install.ps1. |
| `website.ps1` | Exercise dev\website\install.ps1, Nexus Website for Windows. |
| `xenia.ps1` | Exercise apps/xenia/install.ps1. |

## apps/benchmark

206 tests in 19 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_series_and_its_runs` |  |  | A series and its runs. |
| `test_app_log.py` | `test_why_a_series_stopped` |  |  | Why a series stopped. |
| `test_app_log.py` | `test_a_setting_that_is_not_right` |  |  | A setting that is not right. |
| `test_app_log.py` | `test_a_step_that_failed_is_a_warning` |  |  | A step that failed is a warning. |
| `test_app_log.py` | `test_what_the_user_does_with_the_logs` |  |  | What the user does with the logs. |
| `test_app_log.py` | `test_a_log_that_stays_is_an_error_once` |  |  | A log that stays is an error once. |
| `test_app_log.py` | `test_a_history_that_cannot_be_read` |  |  | A history that cannot be read. |
| `test_baseline.py` | `test_a_right_board_is_remembered` |  |  | A right board is remembered. |
| `test_baseline.py` | `test_each_fixed_setting_is_named` |  |  | Each fixed setting is named. |
| `test_baseline.py` | `test_what_changed_since_the_last_series` |  |  | What changed since the last series. |
| `test_baseline.py` | `test_the_desktop_must_be_1920_x_1080_at_100` |  |  | The desktop must be 1920 x 1080 at 100. |
| `test_baseline.py` | `test_no_answer_is_not_right` |  |  | No answer is not right. |
| `test_baseline.py` | `test_a_change_of_the_mitigations_is_named` |  |  | A change of the mitigations is named. |
| `test_baseline.py` | `test_powershell_opens_no_window` |  |  | Powershell opens no window. |
| `test_baseline.py` | `test_the_speed_is_measured_once_after_each_start` |  |  | The speed is measured once after each start. |
| `test_baseline.py` | `test_no_vkpeak_is_said` |  |  | No vkpeak is said. |
| `test_baseline.py` | `test_vkpeak_is_found_where_quickfix_puts_it` |  |  | Vkpeak is found where quickfix puts it. |
| `test_baseline.py` | `test_a_change_of_defender_stops_once` |  |  | A change of defender stops once. |
| `test_baseline.py` | `test_a_folder_above_the_game_counts` |  |  | A folder above the game counts. |
| `test_board.py` | `test_powershell_opens_no_window_over_the_game` |  |  | Its window minimized Cyberpunk 2077 before every run (18-12-2026). |
| `test_cyberpunk.py` | `test_the_agreed_settings_are_written_with_their_place_in_a_list` |  |  | The agreed settings are written with their place in a list. |
| `test_cyberpunk.py` | `test_settings_without_an_agreed_value_are_refused` |  |  | Settings without an agreed value are refused. |
| `test_cyberpunk.py` | `test_a_run_folder_is_counted_when_it_comes_and_when_it_ends` |  |  | A run folder is counted when it comes and when it ends. |
| `test_cyberpunk.py` | `test_a_series_runs_five_times_and_four_count` |  |  | A series runs five times and four count. |
| `test_cyberpunk.py` | `test_a_run_with_upscaling_stops_the_series` |  |  | A run with upscaling stops the series. |
| `test_cyberpunk.py` | `test_a_series_writes_its_steps` |  |  | A series writes its steps. |
| `test_cyberpunk.py` | `test_each_key_waits_for_its_screen_and_none_is_lost` |  |  | 21-12-2026: on timers the first Space came 40 s after the title screen could take it, and the keys for Settings came while the main menu was still building. |
| `test_cyberpunk.py` | `test_the_keys_stop_where_a_screen_does_not_come` |  |  | The keys stop where a screen does not come. |
| `test_cyberpunk.py` | `test_a_run_that_starts_by_the_last_of_the_keys_pressed_again_counts` |  |  | 21-12-2026: the keys pressed once more took 39 s, and the 30 s for the start ended while they were pressed. |
| `test_cyberpunk.py` | `test_a_screen_that_does_not_come_asks_for_a_hand` |  |  | A screen that does not come asks for a hand. |
| `test_driver.py` | `test_the_scenes_take_turns_and_the_warm_up_does_not_count` |  |  | The scenes take turns and the warm up does not count. |
| `test_driver.py` | `test_a_part_is_the_average_of_the_runs_that_count` |  |  | No single run is the truth, not the middle one either (owner, 29-12-2026). |
| `test_driver.py` | `test_an_older_result_has_no_warm_up` |  |  | The baseline of 29-12-2026 was made before it. |
| `test_driver.py` | `test_no_result_is_kept_of_a_test_that_failed` |  |  | No result is kept of a test that failed. |
| `test_driver.py` | `test_no_test_while_the_driver_logs_every_draw` |  |  | No test while the driver logs every draw. |
| `test_driver.py` | `test_the_program_that_fails_says_why` |  |  | A real process, so its exit code and its words are read as those of bc250bench.exe. |
| `test_driver.py` | `test_the_scene_the_board_went_down_in_is_said_once` |  |  | The scene the board went down in is said once. |
| `test_driver.py` | `test_a_result_that_cannot_be_read_is_left_out` |  |  | A result that cannot be read is left out. |
| `test_driver.py` | `test_a_new_driver_is_compared_with_the_one_before` |  |  | A new driver is compared with the one before. |
| `test_driver.py` | `test_a_scene_that_changed_is_not_compared` |  |  | A scene that changed is not compared. |
| `test_driver.py` | `test_a_scene_the_older_result_lacks_is_not_compared` |  |  | A result from before the scene was there: the others are compared, and the page says only what it knows. |
| `test_driver.py` | `test_another_board_is_named` |  |  | Another board is named. |
| `test_driver.py` | `test_the_verdict` |  |  | The verdict. |
| `test_driver.py` | `test_a_scene_whose_runs_differ_more_needs_a_larger_change` |  |  | A scene whose runs differ more needs a larger change. |
| `test_driver.py` | `test_the_warm_up_begins_after_the_scene_has_loaded` |  |  | The warm up begins after the scene has loaded. |
| `test_driver.py` | `test_textures_name_the_video_memory` |  |  | Textures name the video memory. |
| `test_driver.py` | `test_new_effects_name_the_translation` |  |  | New effects name the translation. |
| `test_driver.py` | `test_the_games_come_from_their_own_series` |  |  | The games come from their own series. |
| `test_driver.py` | `test_the_page_from_no_result_to_a_comparison` |  |  | The page from no result to a comparison. |
| `test_driver.py` | `test_the_page_says_to_close_steam_and_never_scrolls` |  |  | The scene Textures needs almost all of the memory (owner, 28-12-2026). |
| `test_driver.py` | `test_stop_keeps_no_half_result` |  |  | Stop keeps no half result. |
| `test_driver.py` | `test_one_at_a_time` |  |  | No series during a driver test, and no driver test beside a game. |
| `test_driver.py` | `test_no_test_while_steam_or_3dmark_runs` |  |  | Their services too, and one that an update let Windows start by itself (owner, 29-12-2026). |
| `test_driver.py` | `test_slower_is_our_orange` |  |  | Slower is our orange. |
| `test_driver.py` | `test_the_drivers_logs_are_on_in_the_warm_up_only` |  |  | Writing them takes time (owner, 29-12-2026). |
| `test_driver.py` | `test_a_test_that_fails_leaves_the_whole_ones` |  |  | A test that fails leaves the whole ones. |
| `test_driver.py` | `test_one_test_alone_keeps_the_others_of_that_driver` |  |  | One test alone keeps the others of that driver. |
| `test_driver.py` | `test_a_test_is_not_compared_with_itself` |  |  | A test is not compared with itself. |
| `test_driver.py` | `test_play_asks_which_tests` |  |  | Play asks which tests. |
| `test_driver.py` | `test_the_tiles_and_the_peaks` |  |  | The tiles and the peaks. |
| `test_driver.py` | `test_steel_nomad_is_started_with_its_button` |  |  | Steel nomad is started with its button. |
| `test_driver.py` | `test_the_button_of_steel_nomad_and_not_of_light` |  |  | Made-up screens: Steel Nomad Light was not seen in 3DMark on the board. |
| `test_driver.py` | `test_a_test_that_was_updated_is_not_compared` |  |  | A test that was updated is not compared. |
| `test_driver.py` | `test_a_failed_steel_nomad_says_why` |  |  | A failed steel nomad says why. |
| `test_driver.py` | `test_a_running_test_is_marked_for_logwatch` |  |  | A running test is marked for logwatch. |
| `test_driver.py` | `test_geekbench_is_read_from_its_page` |  |  | Geekbench is read from its page. |
| `test_driver.py` | `test_a_number_that_is_misread_never_counts` |  |  | A number that is misread never counts. |
| `test_driver.py` | `test_the_copy_as_administrator_only_knows_on_and_off` |  |  | The copy as administrator only knows on and off. |
| `test_driver.py` | `test_without_an_administrator_the_test_goes_on` |  |  | Without an administrator the test goes on. |
| `test_farcry6.py` | `test_a_series_runs_five_times_and_four_count` |  |  | A series runs five times and four count. |
| `test_farcry6.py` | `test_a_start_that_ubisoft_connect_loses_is_done_once_more` |  |  | A start that ubisoft connect loses is done once more. |
| `test_farcry6.py` | `test_a_game_that_never_comes_is_asked_for_twice_only` |  |  | A game that never comes is asked for twice only. |
| `test_farcry6.py` | `test_the_message_of_ubisoft_connect_does_not_always_come` |  |  | The message of ubisoft connect does not always come. |
| `test_farcry6.py` | `test_a_run_with_another_scale_stops_the_series` |  |  | A run with another scale stops the series. |
| `test_farcry6.py` | `test_a_warm_up_without_frames_stops_the_series` |  |  | A warm up without frames stops the series. |
| `test_farcry6.py` | `test_a_later_run_without_frames_does_not_count` |  |  | A later run without frames does not count. |
| `test_farcry6.py` | `test_without_presentmon_nothing_starts` |  |  | Without presentmon nothing starts. |
| `test_farcry6.py` | `test_the_agreed_settings_are_written_and_the_rest_stays` |  |  | The agreed settings are written and the rest stays. |
| `test_farcry6.py` | `test_the_report_is_read` |  |  | The report is read. |
| `test_farcry6.py` | `test_the_run_is_cut_out_of_the_recording` |  |  | The run is cut out of the recording. |
| `test_farcry6.py` | `test_a_recording_starts_and_stops_by_its_name` |  |  | A recording starts and stops by its name. |
| `test_farcry6.py` | `test_ubisoft_connect_installs_and_starts_it` |  |  | Ubisoft connect installs and starts it. |
| `test_frames.py` | `test_both_kinds_of_log_give_the_same_numbers` |  |  | Both kinds of log give the same numbers. |
| `test_frames.py` | `test_a_games_own_log_is_of_the_system_it_is_read_for` |  |  | A games own log is of the system it is read for. |
| `test_frames.py` | `test_a_log_without_every_frame_is_refused` |  |  | A log without every frame is refused. |
| `test_frames.py` | `test_other_files_are_refused` |  |  | Other files are refused. |
| `test_frames.py` | `test_older_mangohud_writes_microseconds` |  |  | Older mangohud writes microseconds. |
| `test_frames.py` | `test_cut` |  |  | Cut. |
| `test_frames.py` | `test_difference_is_clear_only_when_the_runs_do_not_overlap` |  |  | Difference is clear only when the runs do not overlap. |
| `test_frames.py` | `test_difference_is_of_the_averages` |  |  | Difference is of the averages. |
| `test_frames.py` | `test_middle_run` |  |  | Middle run. |
| `test_games.py` | `test_a_gog_game_comes_before_steams` |  |  | A gog game comes before steams. |
| `test_games.py` | `test_the_game_is_installed_in_one_of_steams_libraries` |  |  | The game is installed in one of steams libraries. |
| `test_games.py` | `test_values_are_written_once` |  |  | Values are written once. |
| `test_games.py` | `test_a_result_and_its_frame_times` |  |  | A result and its frame times. |
| `test_games.py` | `test_the_profile_is_found_by_its_title` |  |  | The profile is found by its title. |
| `test_games.py` | `test_the_board_is_read_without_an_administrator` |  |  | The board is read without an administrator. |
| `test_games.py` | `test_no_answer_from_windows_is_dashes` |  |  | No answer from windows is dashes. |
| `test_hand.py` | `test_the_sound_repeats_until_somebody_is_there` |  |  | The sound repeats until somebody is there. |
| `test_hand.py` | `test_the_notification_names_no_window` |  |  | With a window, core flashes its taskbar button, over the game. |
| `test_hand.py` | `test_nothing_opens_over_the_game_and_stop_ends_it_at_once` |  |  | Nothing opens over the game and stop ends it at once. |
| `test_hand.py` | `test_a_notification_shows_all_the_steps` |  |  | A notification shows all the steps. |
| `test_history.py` | `test_a_series_is_kept_with_its_board_and_every_run` |  |  | A series is kept with its board and every run. |
| `test_history.py` | `test_a_resumed_series_stays_one` |  |  | A resumed series stays one. |
| `test_history.py` | `test_a_history_that_cannot_be_saved_stops_no_series` |  |  | A history that cannot be saved stops no series. |
| `test_history.py` | `test_only_bazzite_series_are_added_and_only_once` |  |  | Only bazzite series are added and only once. |
| `test_history.py` | `test_runs_without_a_history_are_put_together` |  |  | Runs without a history are put together. |
| `test_history.py` | `test_the_readings_come_with_a_bazzite_run` |  |  | The readings come with a bazzite run. |
| `test_history.py` | `test_previous_shows_the_chosen_series` |  |  | Previous shows the chosen series. |
| `test_history.py` | `test_a_click_on_a_column_sorts_the_runs` |  |  | A click on a column sorts the runs. |
| `test_history.py` | `test_a_mangohud_log_brings_its_own_kernel` |  |  | A mangohud log brings its own kernel. |
| `test_history.py` | `test_a_run_of_the_warm_up_count_is_the_same_everywhere` |  |  | A run of the warm up count is the same everywhere. |
| `test_history.py` | `test_a_warm_up_has_no_place_and_a_failed_run_gives_its_own_away` |  |  | A warm up has no place and a failed run gives its own away. |
| `test_history.py` | `test_an_older_series_with_four_runs_is_whole` |  |  | Four runs counted before 29-12-2026. |
| `test_history.py` | `test_a_board_that_is_no_table_is_no_error` |  |  | A board that is no table is no error. |
| `test_keys.py` | `test_every_key_of_a_profile_has_a_code` |  |  | Every key of a profile has a code. |
| `test_keys.py` | `test_a_press_is_a_down_and_an_up` |  |  | A press is a down and an up. |
| `test_keys.py` | `test_keys_that_go_together_are_released_the_other_way_around` |  |  | Keys that go together are released the other way around. |
| `test_keys.py` | `test_a_click_lands_on_the_same_spot_of_any_screen` |  |  | A click lands on the same spot of any screen. |
| `test_keys.py` | `test_nothing_is_missing_on_windows` |  |  | Nothing is missing on windows. |
| `test_keys.py` | `test_a_key_is_held_before_its_release` |  |  | Without the hold, Shadow of the Tomb Raider on Windows missed the Down key (18-12-2026). |
| `test_logs.py` | `test_the_runs_folders_are_the_suites` |  |  | The runs folders are the suites. |
| `test_logs.py` | `test_a_games_own_logs_are_of_the_folder_they_are_in` |  |  | A games own logs are of the folder they are in. |
| `test_logs.py` | `test_add_copies_only_new_bazzite_runs` |  |  | Add copies only new bazzite runs. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_both_systems_side_by_side` |  |  | Both systems side by side. |
| `test_main_window.py` | `test_a_window_without_logs` |  |  | A window without logs. |
| `test_main_window.py` | `test_the_portal_stays_closed_during_a_series` |  |  | The portal is closed before a series, so the way back to it does not start it during one. |
| `test_main_window.py` | `test_each_page_has_its_own_symbols` |  |  | Each page has its own symbols. |
| `test_main_window.py` | `test_a_key_on_the_chosen_box_starts_on_the_benchmark_page_only` |  |  | A key on the chosen box starts on the benchmark page only. |
| `test_main_window.py` | `test_print_shows_the_graphs_without_their_symbols` |  |  | Print shows the graphs without their symbols. |
| `test_main_window.py` | `test_print_of_one_log` |  |  | Print of one log. |
| `test_main_window.py` | `test_an_unchecked_log_does_not_count` |  |  | An unchecked log does not count. |
| `test_main_window.py` | `test_view_cuts_the_part_that_counts` |  |  | View cuts the part that counts. |
| `test_main_window.py` | `test_edit_opens_the_file` |  |  | Edit opens the file. |
| `test_main_window.py` | `test_delete_asks_what_to_keep` |  |  | Delete asks what to keep. |
| `test_main_window.py` | `test_add_bazzite_runs` |  |  | Add bazzite runs. |
| `test_main_window.py` | `test_save_writes_one_page` |  |  | Save writes one page. |
| `test_main_window.py` | `test_run_starts_a_series_of_the_chosen_game` |  |  | Run starts a series of the chosen game. |
| `test_main_window.py` | `test_exit_ends_the_game_of_a_series_and_closes` |  |  | Exit ends the game of a series and closes. |
| `test_main_window.py` | `test_a_board_that_restarted_offers_resume_and_discard` |  |  | A board that restarted offers resume and discard. |
| `test_main_window.py` | `test_a_changed_board_is_orange_and_says_what_it_was` |  |  | A changed board is orange and says what it was. |
| `test_main_window.py` | `test_play_asks_first_and_makes_the_board_ready` |  |  | Play asks first and makes the board ready. |
| `test_main_window.py` | `test_a_step_that_was_left_out_is_no_reason_to_ask` |  |  | A step that was left out is no reason to ask. |
| `test_main_window.py` | `test_the_menu_turns_the_question_off` |  |  | The menu turns the question off. |
| `test_main_window.py` | `test_a_wrong_setting_stops_play_until_the_user_wants_it` |  |  | A wrong setting stops play until the user wants it. |
| `test_main_window.py` | `test_a_row_left_out_once_is_checked_again_the_next_time` |  |  | After one test without them, the updaters stayed on for the next series, and nothing said so (20-12-2026). |
| `test_main_window.py` | `test_a_step_that_windows_refused_stops_the_series` |  |  | A step that windows refused stops the series. |
| `test_main_window.py` | `test_a_change_of_defender_stops_the_series_before_the_game` |  |  | A change of defender stops the series before the game. |
| `test_main_window.py` | `test_play_is_colored_when_windows_asks_right_away` |  |  | Play is colored when windows asks right away. |
| `test_measures.py` | `test_the_gpus_power_is_the_graphics_part_and_its_temperature_the_smus` |  |  | The gpus power is the graphics part and its temperature the smus. |
| `test_measures.py` | `test_a_reading_has_every_column` |  |  | A reading has every column. |
| `test_measures.py` | `test_the_driver_is_asked_for_the_gpu_every_5_seconds_and_the_temperatures_every_10` |  |  | The driver is asked for the gpu every 5 seconds and the temperatures every 10. |
| `test_measures.py` | `test_a_board_without_the_driver_gives_dashes` |  |  | A board without the driver gives dashes. |
| `test_measures.py` | `test_the_drive_of_a_game` |  |  | The drive of a game. |
| `test_measures.py` | `test_the_readings_of_the_benchmark_itself` |  |  | The readings of the benchmark itself. |
| `test_names.py` | `test_key` |  |  | Key. |
| `test_names.py` | `test_initials` |  |  | Initials. |
| `test_names.py` | `test_steams_games_in_every_library` |  |  | Steams games in every library. |
| `test_names.py` | `test_nothing_is_joined_when_two_games_fit` |  |  | Nothing is joined when two games fit. |
| `test_names.py` | `test_a_game_that_is_not_installed` |  |  | The two names of the logs come together, and the capitals do not matter. |
| `test_names.py` | `test_the_logs_of_both_systems_are_one_game` |  |  | The logs of both systems are one game. |
| `test_native_build.py` | `test_bc250bench_builds` |  |  | Bc250bench builds. |
| `test_native_build.py` | `test_the_program_knows_every_scene_and_option` |  |  | The program knows every scene and option. |
| `test_ready.py` | `test_every_step_is_done_and_put_back` |  |  | Every step is done and put back. |
| `test_ready.py` | `test_an_app_that_was_cut_off_puts_it_back_at_its_next_start` |  |  | An app that was cut off puts it back at its next start. |
| `test_ready.py` | `test_a_declined_prompt_leaves_the_services` |  |  | A declined prompt leaves the services. |
| `test_ready.py` | `test_the_updaters_count_as_paused_once_windows_let_the_app_ask` |  |  | The updaters count as paused once windows let the app ask. |
| `test_ready.py` | `test_defender_is_read_with_the_same_question` |  |  | Defender is read with the same question. |
| `test_ready.py` | `test_the_open_portal_is_asked_to_close` |  |  | The open portal is asked to close. |
| `test_ready.py` | `test_a_busy_portal_stays_open` |  |  | A busy portal stays open. |
| `test_run.py` | `test_the_games_processes_are_looked_up_only_when_one_is_gone` |  |  | The list of every process is the dear part of a look at the game, and there is one every second. |
| `test_run.py` | `test_a_series_runs_five_times_and_four_count` |  |  | A series runs five times and four count. |
| `test_run.py` | `test_the_agreed_settings_are_written_first` |  |  | The agreed settings are written first. |
| `test_run.py` | `test_a_run_with_other_settings_stops_the_series` |  |  | A run with other settings stops the series. |
| `test_run.py` | `test_a_board_that_changes_stops_the_series` |  |  | A board that changes stops the series. |
| `test_run.py` | `test_a_run_the_keys_do_not_start_is_started_by_hand` |  |  | A run the keys do not start is started by hand. |
| `test_run.py` | `test_stop_ends_the_series_after_the_run` |  |  | Stop ends the series after the run. |
| `test_run.py` | `test_the_desktop_must_be_the_agreed_one` |  |  | The desktop must be the agreed one. |
| `test_run.py` | `test_a_running_game_or_one_never_started_is_refused` |  |  | A running game or one never started is refused. |
| `test_run.py` | `test_a_game_that_closes_stops_the_series` |  |  | A game that closes stops the series. |
| `test_run.py` | `test_a_settings_key_the_game_has_not_written_yet` |  |  | A settings key the game has not written yet. |
| `test_run.py` | `test_a_run_that_hangs_ends_the_game_and_resume_goes_on` |  |  | A run that hangs ends the game and resume goes on. |
| `test_run.py` | `test_a_stopped_series_goes_on_with_the_runs_that_are_left` |  |  | A stopped series goes on with the runs that are left. |
| `test_run.py` | `test_resume_needs_the_board_of_the_start` |  |  | Resume needs the board of the start. |
| `test_run.py` | `test_a_restart_of_the_board_during_a_series` |  |  | A restart of the board during a series. |
| `test_run.py` | `test_what_windows_logged_about_a_restart` |  |  | What windows logged about a restart. |
| `test_run.py` | `test_a_waiting_system_update_stops_the_series_before_it_starts` |  |  | A waiting system update stops the series before it starts. |
| `test_run.py` | `test_keys_lost_while_the_game_stands_still_do_no_harm` |  |  | Keys lost while the game stands still do no harm. |
| `test_run.py` | `test_the_thanks_of_a_first_start_are_closed` |  |  | The thanks of a first start are closed. |
| `test_run.py` | `test_the_menu_is_seen_whichever_row_is_chosen` |  |  | The menu is seen whichever row is chosen. |
| `test_run.py` | `test_the_steps_for_a_hand_fit_the_screen_the_game_shows` |  |  | The steps for a hand fit the screen the game shows. |
| `test_run.py` | `test_the_next_run_starts_as_soon_as_the_results_show` |  |  | The next run starts as soon as the results show. |
| `test_run.py` | `test_the_log_says_which_screens_came` |  |  | The log says which screens came. |
| `test_run.py` | `test_a_series_waits_for_a_hand_as_long_as_it_takes` |  |  | A series waits for a hand as long as it takes. |
| `test_run.py` | `test_stop_while_it_waits_for_a_hand_ends_the_game` |  |  | Stop while it waits for a hand ends the game. |
| `test_run.py` | `test_the_pointer_goes_away` |  |  | The pointer goes away. |
| `test_run.py` | `test_each_run_has_its_readings_and_its_slowest_frames` |  |  | Each run has its readings and its slowest frames. |
| `test_run.py` | `test_a_warm_up_without_gpu_values_stops_the_series` |  |  | A warm up without gpu values stops the series. |
| `test_run.py` | `test_a_game_that_cannot_start_says_why` |  |  | A game that cannot start says why. |
| `test_run.py` | `test_a_gog_game_starts_by_itself` |  |  | No Steam, GOG Galaxy or launcher of its own beside it (owner, 19-12-2026). |
| `test_run.py` | `test_the_board_is_made_ready_first_and_put_back_after` |  |  | The board is made ready first and put back after. |
| `test_run.py` | `test_a_series_that_stops_puts_the_board_back_too` |  |  | A series that stops puts the board back too. |
| `test_screen.py` | `test_every_mark_has_its_picture_and_is_only_seen_where_it_is` |  |  | Every mark has its picture and is only seen where it is. |
| `test_screen.py` | `test_a_menu_that_sways_is_seen_too` |  |  | A menu that sways is seen too. |

## apps/bios

63 tests in 7 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_read_of_the_values` |  |  | A read of the values. |
| `test_app_log.py` | `test_a_dump_that_cannot_be_read` |  |  | A dump that cannot be read. |
| `test_app_log.py` | `test_the_administrators_copy` |  |  | The administrators copy. |
| `test_bios.py` | `test_load_dump` |  |  | Load dump. |
| `test_bios.py` | `test_values_and_defaults` |  |  | Values and defaults. |
| `test_bios.py` | `test_item_states` |  |  | Item states. |
| `test_bios.py` | `test_condition_follows_the_values` |  |  | Condition follows the values. |
| `test_bios.py` | `test_unreadable_value_makes_a_condition_unknown` |  |  | Unreadable value makes a condition unknown. |
| `test_bios.py` | `test_forms_behind_hidden_links` |  |  | Forms behind hidden links. |
| `test_bios.py` | `test_evaluate` |  |  | Evaluate. |
| `test_bios.py` | `test_the_note_says_what_was_read` |  |  | The note says what was read. |
| `test_bios.py` | `test_the_screens_name_their_variables` |  |  | The screens name their variables. |
| `test_bios.py` | `test_running_without_a_table` |  |  | Running without a table. |
| `test_bios.py` | `test_table_round_trip` |  |  | Table round trip. |
| `test_bios.py` | `test_dump_of_a_stock_release` |  |  | Dump of a stock release. |
| `test_bios.py` | `test_dump_with_changed_screens` |  |  | Dump with changed screens. |
| `test_bios.py` | `test_dump_of_an_unknown_release` |  |  | Dump of an unknown release. |
| `test_bios.py` | `test_running_stock` |  |  | Running stock. |
| `test_bios.py` | `test_running_with_other_cbs_layout` |  |  | Running with other cbs layout. |
| `test_bios.py` | `test_running_version_strings` |  |  | Running version strings. |
| `test_bios.py` | `test_smbios_bios_info` |  |  | Smbios bios info. |
| `test_device.py` | `test_identity` |  |  | Identity. |
| `test_device.py` | `test_each_variable_is_asked_for_once` |  |  | Each variable is asked for once. |
| `test_device.py` | `test_personal_data_is_never_read` |  |  | Personal data is never read. |
| `test_device.py` | `test_the_settings_are_read` |  |  | The settings are read. |
| `test_device.py` | `test_what_the_elevated_copy_reads` |  |  | What the elevated copy reads. |
| `test_device.py` | `test_the_elevated_copy_refuses_another_request` |  |  | The elevated copy refuses another request. |
| `test_device.py` | `test_the_elevated_copy_without_the_right` |  |  | The elevated copy without the right. |
| `test_device.py` | `test_reading_the_values` |  |  | The window's side: the request written, the elevated copy run (here in this process), the result read and both files removed; a private variable is never asked for. |
| `test_device.py` | `test_what_each_outcome_says` |  |  | What each outcome says. |
| `test_device.py` | `test_the_elevated_command_from_the_checkout` |  |  | The elevated command from the checkout. |
| `test_device.py` | `test_the_elevated_command_of_the_installed_program` |  |  | The elevated command of the installed program. |
| `test_device.py` | `test_the_entry_point_runs_the_elevated_copy` |  |  | The entry point runs the elevated copy. |
| `test_firmware.py` | `test_volumes_and_nested_files` |  |  | Volumes and nested files. |
| `test_firmware.py` | `test_setup_module_is_unpacked` |  |  | Setup module is unpacked. |
| `test_firmware.py` | `test_variable_takes_the_last_entry_of_its_chain` |  |  | Variable takes the last entry of its chain. |
| `test_firmware.py` | `test_defaults_come_from_std_defaults` |  |  | Defaults come from std defaults. |
| `test_firmware.py` | `test_guid_store_index` |  |  | Guid store index. |
| `test_firmware.py` | `test_invalid_entries_are_skipped` |  |  | Invalid entries are skipped. |
| `test_firmware.py` | `test_a_chain_that_loops_ends` |  |  | A chain that loops ends. |
| `test_firmware.py` | `test_not_a_bios_image` |  |  | Not a bios image. |
| `test_hii.py` | `test_packages_are_found_among_other_bytes` |  |  | Packages are found among other bytes. |
| `test_hii.py` | `test_form_set_header_and_varstore` |  |  | Form set header and varstore. |
| `test_hii.py` | `test_questions` |  |  | Questions. |
| `test_hii.py` | `test_conditions_are_kept_in_postfix_order` |  |  | Conditions are kept in postfix order. |
| `test_hii.py` | `test_string_blocks` |  |  | String blocks. |
| `test_hii.py` | `test_module_without_forms` |  |  | Module without forms. |
| `test_hii.py` | `test_amis_placeholder_string_reads_as_none` |  |  | AMI's string 2, "Can't add string": a line the BIOS fills in while it runs, or a blank spacer (owner, 01-11-2026: the words showed between the Save & Exit rows of the Windows Portable Suite's BIOS Reader). |
| `test_main_window.py` | `test_running_board` |  |  | Running board. |
| `test_main_window.py` | `test_the_apps_own_row` |  |  | The row above the BIOS's tabs: two pages, three actions and the switch (owner, 03-12-2026). |
| `test_main_window.py` | `test_the_rows_actions` |  |  | The rows actions. |
| `test_main_window.py` | `test_read_values_asks_first_and_reads_through_the_prompt` |  |  | Read values asks first and reads through the prompt. |
| `test_main_window.py` | `test_a_declined_prompt_says_so` |  |  | A declined prompt says so. |
| `test_main_window.py` | `test_hidden_items_and_tabs` |  |  | Hidden items and tabs. |
| `test_main_window.py` | `test_submenu_and_help` |  |  | Submenu and help. |
| `test_main_window.py` | `test_bad_dump_file` |  |  | Bad dump file. |
| `test_main_window.py` | `test_show_hidden_is_remembered` |  |  | Show hidden is remembered. |
| `test_main_window.py` | `test_a_link_without_a_name_takes_its_menus` |  |  | A link the BIOS names while it runs (its prompt AMI's placeholder, read as ""): named by the menu it opens. |
| `test_main_window.py` | `test_a_line_without_a_name_is_left_out` |  |  | A setting or a text the BIOS names while it runs has no line; a blank subtitle stays a spacer. |
| `test_main_window.py` | `test_a_long_subtitle_wraps_over_both_columns` |  |  | AMD's overclocking warning, 184 characters in the P5.00 table: wrapped over the whole list, not cut off at the prompt column's edge (owner, 01-11-2026, from the Windows Portable Suite's BIOS Reader). |
| `test_tables.py` | `test_every_stock_release_has_a_table_with_its_fingerprints` |  |  | Every stock release has a table with its fingerprints. |
| `test_tables.py` | `test_p500_table_screens` |  |  | P500 table screens. |
| `test_tables.py` | `test_real_dump` |  |  | Real dump. |

## apps/bootloader

49 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_steps_as_administrator` |  |  | The steps as administrator. |
| `test_app_log.py` | `test_the_elevated_copy_says_why_the_script_did_not_run` |  |  | The elevated copy says why the script did not run. |
| `test_app_log.py` | `test_a_status_and_an_action` |  |  | A status and an action. |
| `test_app_log.py` | `test_starts_that_hung` |  |  | Starts that hung. |
| `test_engine.py` | `test_the_script_is_a_copy_of_the_pre_boot_programs` |  |  | board/install.ps1 is bc250-acpi-efi's, byte for byte: one script, tested once. |
| `test_engine.py` | `test_the_program_is_the_one_its_checksum_names` |  |  | The program is the one its checksum names. |
| `test_engine.py` | `test_the_script_knows_every_action_the_app_runs` |  |  | The script knows every action the app runs. |
| `test_engine.py` | `test_the_elevated_copy_runs_the_script_and_writes_its_output` |  |  | The elevated copy runs the script and writes its output. |
| `test_engine.py` | `test_the_elevated_copy_takes_only_its_own_actions_and_file` |  |  | The elevated copy takes only its own actions and file. |
| `test_engine.py` | `test_the_elevated_command_from_a_checkout` |  |  | The elevated command from a checkout. |
| `test_engine.py` | `test_the_elevated_command_of_the_installed_program` |  |  | The elevated command of the installed program. |
| `test_engine.py` | `test_read_output_takes_utf8_and_the_consoles_code_page` |  |  | Read output takes utf8 and the consoles code page. |
| `test_engine.py` | `test_the_runner_gives_the_output_when_the_action_ended` |  |  | The runner gives the output when the action ended. |
| `test_engine.py` | `test_the_runner_says_when_the_prompt_was_declined` |  |  | The runner says when the prompt was declined. |
| `test_engine.py` | `test_the_runner_says_when_windows_did_not_start_the_action` |  |  | The runner says when windows did not start the action. |
| `test_engine.py` | `test_the_runner_takes_only_the_scripts_actions` |  |  | The runner takes only the scripts actions. |
| `test_engine.py` | `test_status_of_a_board_that_keeps_the_fix` |  |  | Status of a board that keeps the fix. |
| `test_engine.py` | `test_status_after_a_start_through_the_test_entry` |  |  | Status after a start through the test entry. |
| `test_engine.py` | `test_status_of_a_board_without_the_fix` |  |  | Status of a board without the fix. |
| `test_engine.py` | `test_the_entry_for_the_next_start_only` |  |  | The entry for the next start only. |
| `test_engine.py` | `test_text_that_is_no_status` |  |  | Text that is no status. |
| `test_engine.py` | `test_the_test_entry_is_not_taken_for_the_kept_one` |  |  | Its name starts with the kept entry's: first in the order, it does not count as kept. |
| `test_engine.py` | `test_the_fixs_tables_among_the_ones_windows_loaded` |  |  | The fixs tables among the ones windows loaded. |
| `test_engine.py` | `test_the_boards_gpu_among_windows_devices` |  |  | The boards gpu among windows devices. |
| `test_engine.py` | `test_a_bios_version_that_looks_modded` |  |  | A bios version that looks modded. |
| `test_engine.py` | `test_the_registry_reads_work_on_this_machine` |  |  | Read only, whatever the machine is: lists of names, no error. |
| `test_engine.py` | `test_the_start_log_is_read_with_what_each_start_reached` |  |  | The start log is read with what each start reached. |
| `test_engine.py` | `test_the_hung_restarts_are_none_or_unknown` |  |  | The hung restarts are none or unknown. |
| `test_engine.py` | `test_the_app_reads_the_lines_the_script_writes` |  |  | The words parse_status looks for are the script's own. |
| `test_engine.py` | `test_the_idle_states_follow_the_port_of_c2` |  |  | The idle states follow the port of c2. |
| `test_engine.py` | `test_the_installer_says_that_the_board_is_unchanged` |  |  | The installer says that the board is unchanged. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_is_the_suites_template_and_opening_it_asks_for_no_administrator` |  |  | The window is the suites template and opening it asks for no administrator. |
| `test_main_window.py` | `test_the_first_box_shows_whether_windows_loaded_the_fixs_tables` |  |  | The first box shows whether windows loaded the fixs tables. |
| `test_main_window.py` | `test_before_a_status_keep_is_off_and_the_rest_is_on` |  |  | Before a status keep is off and the rest is on. |
| `test_main_window.py` | `test_status_runs_without_a_question_and_fills_both_pages` |  |  | Status runs without a question and fills both pages. |
| `test_main_window.py` | `test_the_start_log_shows_the_newest_start_first` |  |  | The start log shows the newest start first. |
| `test_main_window.py` | `test_keep_is_on_after_a_start_through_the_test_entry` |  |  | Keep is on after a start through the test entry. |
| `test_main_window.py` | `test_a_test_start_without_the_fixs_tables_is_not_called_good` |  |  | A test start without the fixs tables is not called good. |
| `test_main_window.py` | `test_the_hint_after_a_test_names_the_next_step` |  |  | The hint after a test names the next step. |
| `test_main_window.py` | `test_remove_is_off_on_a_board_without_the_fix` |  |  | Remove is off on a board without the fix. |
| `test_main_window.py` | `test_a_no_runs_nothing` |  |  | A no runs nothing. |
| `test_main_window.py` | `test_a_machine_that_is_no_bc250_is_warned_first` |  |  | A machine that is no bc250 is warned first. |
| `test_main_window.py` | `test_a_bios_that_looks_modded_is_warned_about_first` |  |  | A bios that looks modded is warned about first. |
| `test_main_window.py` | `test_a_failed_action_says_so_and_shows_the_output` |  |  | A failed action says so and shows the output. |
| `test_main_window.py` | `test_a_status_that_could_not_be_read_keeps_the_old_one` |  |  | A status that could not be read keeps the old one. |
| `test_main_window.py` | `test_a_declined_prompt_changes_nothing` |  |  | A declined prompt changes nothing. |
| `test_main_window.py` | `test_every_question_ends_with_the_administrator_line` |  |  | A dialog asks one question: the question first, one fact per line, the prompt last. |

## apps/cec

22 tests in 4 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_bus.py` | `test_each_word_sends_its_messages` |  |  | Each word sends its messages. |
| `test_bus.py` | `test_the_tv_says_whether_it_is_on` |  |  | The tv says whether it is on. |
| `test_bus.py` | `test_the_mask_always_has_the_bit_the_cable_wants` |  |  | The mask always has the bit the cable wants. |
| `test_bus.py` | `test_what_is_wrong_is_said` |  |  | What is wrong is said. |
| `test_bus.py` | `test_a_tv_that_takes_the_question_but_says_nothing` |  |  | A tv that takes the question but says nothing. |
| `test_bus.py` | `test_a_word_it_does_not_know_goes_nowhere` |  |  | A word it does not know goes nowhere. |
| `test_bus.py` | `test_what_the_tv_asks_is_answered` |  |  | What the tv asks is answered. |
| `test_bus.py` | `test_who_is_shown_is_answered_only_while_it_is_this_board` |  |  | Who is shown is answered only while it is this board. |
| `test_driver.py` | `test_a_request_has_the_drivers_layout` |  |  | A request has the drivers layout. |
| `test_driver.py` | `test_an_answer_is_read_back` |  |  | An answer is read back. |
| `test_helper.py` | `test_the_window_talks_to_the_helper_and_closing_ends_it` |  |  | The window talks to the helper and closing ends it. |
| `test_helper.py` | `test_no_driver_is_said_and_the_helper_stays` |  |  | No driver is said and the helper stays. |
| `test_helper.py` | `test_a_no_at_windows_question_is_told` |  |  | A no at windows question is told. |
| `test_helper.py` | `test_only_a_pipe_of_the_window_is_opened` |  |  | Only a pipe of the window is opened. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_opens` |  |  | The window opens. |
| `test_main_window.py` | `test_each_button_says_its_word` |  |  | Each button says its word. |
| `test_main_window.py` | `test_after_a_change_of_power_the_tv_is_asked_again` |  |  | After a change of power the tv is asked again. |
| `test_main_window.py` | `test_what_went_wrong_is_shown_until_it_works` |  |  | What went wrong is shown until it works. |
| `test_main_window.py` | `test_without_the_drivers_command_the_buttons_are_off` |  |  | Without the drivers command the buttons are off. |
| `test_main_window.py` | `test_the_input_is_named` |  |  | The input is named. |

## apps/check

246 tests in 23 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_run` |  |  | A run. |
| `test_app_log.py` | `test_a_run_that_does_not_start` |  |  | A run that does not start. |
| `test_app_log.py` | `test_the_settings` |  |  | The settings. |
| `test_bench.py` | `test_the_baseline_has_its_fixed_place` |  |  | The baseline has its fixed place. |
| `test_bench.py` | `test_bench_line_with_and_without_the_time` |  |  | Bench line with and without the time. |
| `test_bench.py` | `test_the_last_bench_line_of_a_report` |  |  | The last bench line of a report. |
| `test_bench.py` | `test_scores_against_the_baseline` |  |  | Scores against the baseline. |
| `test_bench.py` | `test_without_a_baseline_the_stored_scores_count` |  |  | Without a baseline the stored scores count. |
| `test_bench.py` | `test_baseline_files` |  |  | Baseline files. |
| `test_bench.py` | `test_describe_baseline` |  |  | Describe baseline. |
| `test_bench.py` | `test_history_from_the_report_folder_first` |  |  | History from the report folder first. |
| `test_bench.py` | `test_history_dialog` |  |  | History dialog. |
| `test_catalog.py` | `test_catalog_has_the_engines_tests` |  |  | Catalog has the engines tests. |
| `test_catalog.py` | `test_each_test_is_in_one_category` |  |  | Each test is in one category. |
| `test_catalog.py` | `test_the_wiki_lists_each_category_with_its_tests` |  |  | The wiki lists each category with its tests. |
| `test_cleanup.py` | `test_only_files_with_a_runs_time_have_a_stamp` |  |  | Only files with a runs time have a stamp. |
| `test_cleanup.py` | `test_old_files_or_all_of_them_are_collected` |  |  | Old files or all of them are collected. |
| `test_cleanup.py` | `test_a_row_for_each_day_and_folder` |  |  | A row for each day and folder. |
| `test_cleanup.py` | `test_the_choice_counts_what_goes` |  |  | The choice counts what goes. |
| `test_cleanup.py` | `test_what_is_kept_stays` |  |  | All, then one row turned to Keep on the keep page: the rest goes, the baseline and the history stay. |
| `test_cleanup.py` | `test_canceling_removes_nothing` |  |  | Canceling removes nothing. |
| `test_cleanup.py` | `test_all_without_files_still_empties_the_history` |  |  | All without files still empties the history. |
| `test_cleanup.py` | `test_the_desktop_folder_is_windows_own` |  |  | The desktop folder is windows own. |
| `test_engine.py` | `test_engine_is_ascii` |  |  | Engine is ascii. |
| `test_engine.py` | `test_each_kind_of_event_gets_its_advice` |  |  | Each kind of event gets its advice. |
| `test_engine.py` | `test_the_last_events_before_a_start` |  |  | Oldest first, without the harmless ones and never one from after the start. |
| `test_engine.py` | `test_frametimes_of_a_presentmon_capture` |  |  | Test 48 on a capture of 990 frames at 16.7 ms and 10 at 50 ms; the -stats file is not a capture. |
| `test_findings.py` | `test_each_tests_lines_and_hints` |  |  | Each tests lines and hints. |
| `test_findings.py` | `test_entries_from_the_newest_results` |  |  | Entries from the newest results. |
| `test_findings.py` | `test_warnings_lists_the_tests_with_a_warning` |  |  | Warnings lists the tests with a warning. |
| `test_findings.py` | `test_errors_shows_only_the_error_lines` |  |  | Errors shows only the error lines. |
| `test_findings.py` | `test_hints_lists_every_test_with_a_hint` |  |  | Hints lists every test with a hint. |
| `test_findings.py` | `test_a_report_that_is_gone` |  |  | A report that is gone. |
| `test_findings.py` | `test_nothing_to_show` |  |  | Nothing to show. |
| `test_findings.py` | `test_the_report_is_shown_without_the_user_name` |  |  | The report is shown without the user name. |
| `test_findings.py` | `test_the_dialog_opens_a_test_and_its_report` |  |  | The dialog opens a test and its report. |
| `test_findings.py` | `test_the_dialogs_link_to_the_report_round_trips` |  |  | The link in the HTML, as QTextBrowser gives it back, names the same file. |
| `test_gamecfg.py` | `test_keys` |  |  | Keys. |
| `test_gamecfg.py` | `test_unknown_game_has_the_defaults` |  |  | Unknown game has the defaults. |
| `test_gamecfg.py` | `test_save_and_load_with_the_interval_held_in_its_limits` |  |  | Save and load with the interval held in its limits. |
| `test_gamecfg.py` | `test_wrong_values_fall_back_to_the_defaults` |  |  | Wrong values fall back to the defaults. |
| `test_gamecfg.py` | `test_remember_lists_the_game_and_keeps_its_settings` |  |  | Remember lists the game and keeps its settings. |
| `test_gamecfg.py` | `test_runtime_adds_up` |  |  | Runtime adds up. |
| `test_gamecfg.py` | `test_session_files_newest_first` |  |  | Session files newest first. |
| `test_gamecheck.py` | `test_frame_times_from_either_column` |  |  | Frame times from either column. |
| `test_gamecheck.py` | `test_read_frame_times_joins_the_logs` |  |  | Read frame times joins the logs. |
| `test_gamecheck.py` | `test_frametime_stats` |  |  | Frametime stats. |
| `test_gamecheck.py` | `test_summary_round_trip` |  |  | Summary round trip. |
| `test_gamecheck.py` | `test_no_samples` |  |  | No samples. |
| `test_gamecheck.py` | `test_frametime_verdicts` |  |  | Frametime verdicts. |
| `test_gamecheck.py` | `test_no_fps_says_why` |  |  | No fps says why. |
| `test_gamecheck.py` | `test_limit` |  |  | Limit. |
| `test_gamecheck.py` | `test_memory` |  |  | Memory. |
| `test_gamecheck.py` | `test_heat_and_clocks_and_fan` |  |  | Heat and clocks and fan. |
| `test_gamecheck.py` | `test_event_logs` |  |  | Event logs. |
| `test_gamecheck.py` | `test_short_session` |  |  | Short session. |
| `test_gamemon.py` | `test_the_driver_is_read_as_test_41` |  |  | The driver is read as test 41. |
| `test_gamemon.py` | `test_no_driver_or_no_reading_is_none` |  |  | Issue 313: the driver is asked directly. |
| `test_gamemon.py` | `test_gpu_share_per_process` |  |  | Gpu share per process. |
| `test_gamemon.py` | `test_sample` |  |  | Sample. |
| `test_gamemon.py` | `test_gpu_load_falls_back_to_the_driver` |  |  | Gpu load falls back to the driver. |
| `test_gamemon.py` | `test_game_tree_follows_a_launcher_that_ended` |  |  | Game tree follows a launcher that ended. |
| `test_gamemon.py` | `test_game_tree_keeps_the_last_list_when_windows_gives_none` |  |  | Game tree keeps the last list when windows gives none. |
| `test_gamemon.py` | `test_find_presentmon` |  |  | Find presentmon. |
| `test_gamemon.py` | `test_presentmon_argv_uses_the_documented_options` |  |  | Presentmon argv uses the documented options. |
| `test_gamemon.py` | `test_frame_log_fps_and_frame_times` |  |  | Frame log fps and frame times. |
| `test_gamemon.py` | `test_frame_log_without_presentmon` |  |  | Frame log without presentmon. |
| `test_gamemon.py` | `test_frame_log_says_why_presentmon_recorded_nothing` |  |  | Frame log says why presentmon recorded nothing. |
| `test_gamemon.py` | `test_frame_log_note_for_few_frames` |  |  | Frame log note for few frames. |
| `test_gamemon.py` | `test_identify` |  |  | Identify. |
| `test_gamemon.py` | `test_parse_args` |  |  | Parse args. |
| `test_gamemon.py` | `test_game_command` |  |  | Game command. |
| `test_gamemon.py` | `test_launch_line_in_a_release` |  |  | Launch line in a release. |
| `test_gamemon.py` | `test_launch_line_in_a_checkout_runs_the_monitor` |  |  | Launch line in a checkout runs the monitor. |
| `test_gamemon.py` | `test_record_a_session` |  |  | Record a session. |
| `test_gamemon.py` | `test_main_starts_the_game_and_counts_its_time_with_recording_off` |  |  | Main starts the game and counts its time with recording off. |
| `test_gamemon.py` | `test_main_without_a_game_or_with_a_missing_one` |  |  | Main without a game or with a missing one. |
| `test_gamemon.py` | `test_presentmon_said_reads_its_utf16_error_line` |  |  | Presentmon said reads its utf16 error line. |
| `test_graph.py` | `test_kind_of_each_file` |  |  | Kind of each file. |
| `test_graph.py` | `test_newest_first_and_the_report_folders_copy_wins` |  |  | Newest first and the report folders copy wins. |
| `test_graph.py` | `test_stress_panels` |  |  | Stress panels. |
| `test_graph.py` | `test_benchmark_history_against_the_baseline` |  |  | Benchmark history against the baseline. |
| `test_graph.py` | `test_benchmark_history_without_a_baseline` |  |  | Benchmark history without a baseline. |
| `test_graph.py` | `test_disk_write_with_the_cache_running_out` |  |  | Disk write with the cache running out. |
| `test_graph.py` | `test_speed_test_history_with_its_byte_order_mark` |  |  | Speed test history with its byte order mark. |
| `test_graph.py` | `test_any_csv_and_an_unreadable_one` |  |  | Any csv and an unreadable one. |
| `test_graph.py` | `test_line_chart_zoom_and_hover` |  |  | Line chart zoom and hover. |
| `test_graph.py` | `test_bar_chart_hit` |  |  | Bar chart hit. |
| `test_graph.py` | `test_nice_range` |  |  | Nice range. |
| `test_graph.py` | `test_the_graphs_of_each_test` |  |  | The graphs of each test. |
| `test_graph.py` | `test_open_csv_without_a_program` |  |  | Open csv without a program. |
| `test_history.py` | `test_the_board_and_windows_from_the_identity_tests` |  |  | The board and windows from the identity tests. |
| `test_history.py` | `test_the_driver_of_the_first_adapter_without_a_bc250_gpu` |  |  | The driver of the first adapter without a bc250 gpu. |
| `test_history.py` | `test_mitigations_off_when_windows_reports_none` |  |  | Mitigations off when windows reports none. |
| `test_history.py` | `test_the_measurements_of_tests_41_to_44` |  |  | The measurements of tests 41 to 44. |
| `test_history.py` | `test_the_cus_of_each_shader_array_as_administrator` |  |  | The cus of each shader array as administrator. |
| `test_history.py` | `test_an_unknown_cu_count_in_the_configuration` |  |  | An unknown cu count in the configuration. |
| `test_history.py` | `test_the_database_is_in_the_apps_data_folder` |  |  | The database is in the apps data folder. |
| `test_history.py` | `test_a_window_run_with_its_results_and_numbers` |  |  | A window run with its results and numbers. |
| `test_history.py` | `test_paths_are_stored_without_the_user_name` |  |  | Paths are stored without the user name. |
| `test_history.py` | `test_the_newest_result_of_each_test` |  |  | The newest result of each test. |
| `test_history.py` | `test_a_run_without_results_is_not_listed` |  |  | A run without results is not listed. |
| `test_history.py` | `test_a_deleted_run_takes_its_results_and_numbers` |  |  | A deleted run takes its results and numbers. |
| `test_history.py` | `test_system_details_are_left_out_and_scrubbed` |  |  | System details are left out and scrubbed. |
| `test_history.py` | `test_runs_whose_report_was_removed` |  |  | Runs whose report was removed. |
| `test_history.py` | `test_clear_empties_the_history` |  |  | Clear empties the history. |
| `test_history.py` | `test_stored_reports_are_imported_once` |  |  | Stored reports are imported once. |
| `test_history.py` | `test_the_report_of_a_window_run_is_not_imported_again` |  |  | The report of a window run is not imported again. |
| `test_history.py` | `test_a_missing_reports_folder_imports_nothing` |  |  | A missing reports folder imports nothing. |
| `test_history.py` | `test_a_damaged_database_is_moved_aside` |  |  | A damaged database is moved aside. |
| `test_history.py` | `test_a_database_with_a_trigger_is_moved_aside` |  |  | A database with a trigger is moved aside. |
| `test_history.py` | `test_a_history_that_cannot_be_opened_is_none` |  |  | A history that cannot be opened is none. |
| `test_ingame.py` | `test_helpers` |  |  | Helpers. |
| `test_ingame.py` | `test_empty_page` |  |  | Empty page. |
| `test_ingame.py` | `test_the_sessions_of_every_game` |  |  | The sessions of every game. |
| `test_ingame.py` | `test_a_session_is_read_once` |  |  | A session is read once. |
| `test_ingame.py` | `test_without_presentmon_it_says_so` |  |  | Without presentmon it says so. |
| `test_ingame.py` | `test_settings_are_saved` |  |  | Settings are saved. |
| `test_ingame.py` | `test_copy_gives_the_launch_line` |  |  | Copy gives the launch line. |
| `test_ingame.py` | `test_the_games_that_will_not_start` |  |  | The games that will not start. |
| `test_integrity.py` | `test_a_release_runs_its_own_engine` |  |  | A release runs its own engine. |
| `test_integrity.py` | `test_a_release_refuses_a_changed_engine` |  |  | A release refuses a changed engine. |
| `test_integrity.py` | `test_a_release_without_a_checksum_is_blocked` |  |  | A release without a checksum is blocked. |
| `test_integrity.py` | `test_a_missing_or_odd_engine_is_refused` |  |  | A missing or odd engine is refused. |
| `test_integrity.py` | `test_the_checkout_runs_its_engine` |  |  | The checkout runs its engine. |
| `test_integrity.py` | `test_the_recorded_checksum_is_the_engines_own` |  |  | The recorded checksum is the engines own. |
| `test_integrity.py` | `test_the_checkout_has_no_recorded_checksum` |  |  | tools/stage_app.py writes _build_info.py into the release tree only, never into the checkout. |
| `test_integrity.py` | `test_no_user_folder_in_the_problems` |  |  | No user folder in the problems. |
| `test_integrity.py` | `test_the_line_of_the_verdict` |  |  | The line of the verdict. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_engine_is_beside_the_package` |  |  | The engine is beside the package. |
| `test_main_window.py` | `test_the_window_has_five_pages` |  |  | The window has five pages. |
| `test_main_window.py` | `test_the_menu_holds_the_rest` |  |  | The menu holds the rest. |
| `test_main_window.py` | `test_boxes_count_the_newest_stored_results` |  |  | Boxes count the newest stored results. |
| `test_main_window.py` | `test_a_category_shows_what_its_tests_found` |  |  | A category shows what its tests found. |
| `test_main_window.py` | `test_a_category_opens_and_escape_goes_back` |  |  | A category opens and escape goes back. |
| `test_main_window.py` | `test_every_test_has_a_button` |  |  | Every test has a button. |
| `test_main_window.py` | `test_a_skipped_test_is_not_run` |  |  | A skipped test is not run. |
| `test_main_window.py` | `test_play_leaves_out_the_tests_that_load_the_board` |  |  | Play leaves out the tests that load the board. |
| `test_main_window.py` | `test_the_question_can_take_stress_out_of_run_all` |  |  | The question can take stress out of run all. |
| `test_main_window.py` | `test_play_runs_the_open_category` |  |  | Play runs the open category. |
| `test_main_window.py` | `test_opt_in_tests_carry_their_options` |  |  | Opt in tests carry their options. |
| `test_main_window.py` | `test_the_engine_words_its_lines_for_the_window` |  |  | The engine words its lines for the window. |
| `test_main_window.py` | `test_a_declined_question_runs_nothing` |  |  | A declined question runs nothing. |
| `test_main_window.py` | `test_each_question_asks_first_and_names_the_prompt_last` |  |  | Each question asks first and names the prompt last. |
| `test_main_window.py` | `test_the_question_holds_the_options` |  |  | The question holds the options. |
| `test_main_window.py` | `test_the_options_are_kept_but_the_baseline_is_not` |  |  | The options are kept but the baseline is not. |
| `test_main_window.py` | `test_a_run_shows_its_lines_and_results` |  |  | A run shows its lines and results. |
| `test_main_window.py` | `test_a_declined_prompt_says_so` |  |  | A declined prompt says so. |
| `test_main_window.py` | `test_the_line_of_a_checkout` |  |  | The line of a checkout. |
| `test_main_window.py` | `test_a_blocked_engine_runs_nothing` |  |  | A blocked engine runs nothing. |
| `test_main_window.py` | `test_closing_during_a_run_asks` |  |  | Closing during a run asks. |
| `test_main_window.py` | `test_every_page_fits` |  |  | No row of a page goes under the line at the bottom. |
| `test_main_window.py` | `test_what_starts_a_run_is_colored_while_windows_asks_for_an_administrator` |  |  | What starts a run is colored while windows asks for an administrator. |
| `test_privacy.py` | `test_names_are_masked_as_whole_words` |  |  | Names are masked as whole words. |
| `test_privacy.py` | `test_folders_are_written_for_anyone` |  |  | Folders are written for anyone. |
| `test_privacy.py` | `test_machine_values_and_patterns` |  |  | Machine values and patterns. |
| `test_privacy.py` | `test_addresses_but_not_times_or_versions` |  |  | Addresses but not times or versions. |
| `test_privacy.py` | `test_the_speed_test_is_masked` |  |  | The speed test is masked. |
| `test_privacy.py` | `test_the_boards_name_is_no_computer_name_to_mask` |  |  | This board is called BC-250, and every report says BC-250 board detected. |
| `test_privacy.py` | `test_machine_secrets_read_every_source` |  |  | Machine secrets read every source. |
| `test_privacy.py` | `test_a_report_is_masked_in_place` |  |  | A report is masked in place. |
| `test_privacy.py` | `test_this_machines_redactor_builds` |  |  | The readers answer on any Windows, under a user's rights. |
| `test_privacy.py` | `test_smbios_is_parsed` |  |  | Smbios is parsed. |
| `test_privacy.py` | `test_a_drive_descriptor_and_the_cores_are_parsed` |  |  | A drive descriptor and the cores are parsed. |
| `test_readme.py` | `test_manual_is_the_chapter` |  |  | Manual is the chapter. |
| `test_readme.py` | `test_manual_markdown_for_qt` |  |  | Manual markdown for qt. |
| `test_readme.py` | `test_other_chapters_open_online` |  |  | Other chapters open online. |
| `test_readme.py` | `test_manual_view_shows_the_chapter` |  |  | Manual view shows the chapter. |
| `test_readme.py` | `test_help_is_a_readable_page` |  |  | The chapter in a column, its sections on the left, a search field, Back and Wiki. |
| `test_readme.py` | `test_a_local_page_opens_and_back_returns` |  |  | A local page opens and back returns. |
| `test_readme.py` | `test_an_unreadable_page_names_no_folder` |  |  | An unreadable page names no folder. |
| `test_readme.py` | `test_the_contents_skip_code_blocks` |  |  | The contents skip code blocks. |
| `test_runhistory.py` | `test_what_ran` |  |  | What ran. |
| `test_runhistory.py` | `test_the_runs_newest_first` |  |  | The runs newest first. |
| `test_runhistory.py` | `test_the_dates_pick_the_runs` |  |  | The dates pick the runs. |
| `test_runhistory.py` | `test_the_menu_of_the_dates` |  |  | The menu of the dates. |
| `test_runhistory.py` | `test_one_run_with_its_results_and_numbers` |  |  | One run with its results and numbers. |
| `test_runhistory.py` | `test_two_runs_compared` |  |  | Two runs compared. |
| `test_runhistory.py` | `test_compare_offers_the_other_runs` |  |  | With a controller one run is chosen at a time: Compare asks for the second. |
| `test_runhistory.py` | `test_render_compare_reads_from_older_to_newer` |  |  | Render compare reads from older to newer. |
| `test_runhistory.py` | `test_render_run_shows_the_report_without_the_user_name` |  |  | Render run shows the report without the user name. |
| `test_runhistory.py` | `test_the_report_of_the_selected_run` |  |  | The report of the selected run. |
| `test_runhistory.py` | `test_a_test_link_opens_its_page` |  |  | A test link opens its page. |
| `test_runhistory.py` | `test_a_new_run_shows_after_reload` |  |  | A new run shows after reload. |
| `test_runhistory.py` | `test_without_a_history` |  |  | Without a history. |
| `test_runhistory.py` | `test_an_empty_history` |  |  | An empty history. |
| `test_runner.py` | `test_a_run_gives_each_test_its_result_and_hints` |  |  | A run gives each test its result and hints. |
| `test_runner.py` | `test_the_engine_gets_the_runs_options` |  |  | The engine gets the runs options. |
| `test_runner.py` | `test_stop_ends_the_run_and_the_running_test_is_not_run` |  |  | Stop ends the run and the running test is not run. |
| `test_runner.py` | `test_a_declined_prompt_runs_nothing` |  |  | A declined prompt runs nothing. |
| `test_runner.py` | `test_a_failed_start_says_why` |  |  | A failed start says why. |
| `test_runner.py` | `test_a_second_run_waits_for_the_first` |  |  | A second run waits for the first. |
| `test_scores.py` | `test_stats_count_each_result` |  |  | Stats count each result. |
| `test_scores.py` | `test_health_score_counts_passed_and_info_fully_warnings_half_failures_zero` |  |  | Health score counts passed and info fully warnings half failures zero. |
| `test_scores.py` | `test_score_color_steps` |  |  | Score color steps. |
| `test_scores.py` | `test_card_tiles_are_the_windows_boxes` |  |  | Card tiles are the windows boxes. |
| `test_scores.py` | `test_card_tiles_before_any_run` |  |  | Card tiles before any run. |
| `test_scores.py` | `test_results_card_draws_offscreen` |  |  | Results card draws offscreen. |
| `test_script_driver.py` | `test_the_scripts_offsets_are_those_of_cores_layouts` |  |  | The scripts offsets are those of cores layouts. |
| `test_script_driver.py` | `test_the_scripts_questions_are_cores` |  |  | The scripts questions are cores. |
| `test_script_driver.py` | `test_no_reading_starts_the_drivers_tool` |  |  | Nothing starts it anymore: the stages, the clock steps and the CPU's voltage were the last three. |
| `test_script_driver.py` | `test_the_scripts_log_question_is_cores` |  |  | The C# names each place in the driver's log answer; core's kmd.Log has the same. |
| `test_script_driver.py` | `test_the_scripts_state_is_read_where_core_reads_it` |  |  | The driver's settings and records come from its own store in the registry, and the default from this install. |
| `test_script_driver.py` | `test_the_scripts_cpu_question_is_cores` |  |  | The readback is the one question with HardwareAccess: the driver asks the chip, and sets nothing. |
| `test_script_driver.py` | `test_the_stages_are_read_from_the_drivers_store` |  |  | The stages are read from the drivers store. |
| `test_settings.py` | `test_settings_share_the_test_options_ini` |  |  | Settings share the test options ini. |
| `test_settings.py` | `test_a_check_box_is_its_setting` |  |  | A check box is its setting. |
| `test_settings.py` | `test_without_admin_the_setting_is_off_for_the_session` |  |  | Without admin the setting is off for the session. |
| `test_settings.py` | `test_privacy_says_what_goes_over_the_network` |  |  | Privacy says what goes over the network. |
| `test_settings.py` | `test_the_system_overview_shows_its_boxes` |  |  | The system overview shows its boxes. |
| `test_settings.py` | `test_the_overview_from_what_windows_gives` |  |  | The overview from what windows gives. |
| `test_settings.py` | `test_the_overview_reads_the_test_history` |  |  | The overview reads the test history. |
| `test_settings.py` | `test_the_bios_is_rated_as_test_00_does` |  |  | The bios is rated as test 00 does. |
| `test_settings.py` | `test_the_overview_reads_this_board` |  |  | On any Windows, under a user's rights: the BIOS, the cores and the drive Windows runs from. |
| `test_settings.py` | `test_the_results_card_saves_copies_and_shows` |  |  | The results card saves copies and shows. |
| `test_settings.py` | `test_a_long_run_in_the_background_gets_the_notice` |  |  | A long run in the background gets the notice. |
| `test_steamlines.py` | `test_launch_options_reads_apps_only_and_unescapes` |  |  | Launch options reads apps only and unescapes. |
| `test_steamlines.py` | `test_lines_without_gamemon_are_left_alone` |  |  | Lines without gamemon are left alone. |
| `test_steamlines.py` | `test_release_line` |  |  | Release line. |
| `test_steamlines.py` | `test_checkout_line_and_each_missing_part` |  |  | Checkout line and each missing part. |
| `test_steamlines.py` | `test_fixed_line_keeps_what_surrounds_the_gamemon_part` |  |  | Fixed line keeps what surrounds the gamemon part. |
| `test_steamlines.py` | `test_stale_lines_over_every_user_with_names_from_any_library` |  |  | Stale lines over every user with names from any library. |
| `test_steamlines.py` | `test_installed_games_and_the_game_of_a_program` |  |  | Installed games and the game of a program. |
| `test_steamlines.py` | `test_no_steam_or_no_name` |  |  | No steam or no name. |
| `test_steamlines.py` | `test_from_checkout` |  |  | From checkout. |
| `test_steamlines.py` | `test_scan_reads_only` |  |  | Scan reads only. |
| `test_sysscore.py` | `test_sections_of_a_report` |  |  | Sections of a report. |
| `test_sysscore.py` | `test_read_sections_puts_the_newest_first` |  |  | Read sections puts the newest first. |
| `test_sysscore.py` | `test_read_sections_skips_a_report_it_cannot_read` |  |  | Read sections skips a report it cannot read. |
| `test_sysscore.py` | `test_cu_count_from_test_21_and_the_benchmark` |  |  | Cu count from test 21 and the benchmark. |
| `test_sysscore.py` | `test_cpu_topology_from_test_25_and_the_benchmark` |  |  | Cpu topology from test 25 and the benchmark. |
| `test_sysscore.py` | `test_bios_version_and_disk_read` |  |  | Bios version and disk read. |
| `test_sysscore.py` | `test_acpi_fix_from_test_70_and_test_26` |  |  | Acpi fix from test 70 and test 26. |
| `test_sysscore.py` | `test_mitigations_off_by_tests_24_rule` |  |  | Mitigations off by tests 24 rule. |
| `test_sysscore.py` | `test_iommu_and_page_file` |  |  | Iommu and page file. |
| `test_sysscore.py` | `test_balanced_cus` |  |  | Balanced cus. |
| `test_sysscore.py` | `test_a_stock_board_set_up_as_recommended_scores_100` |  |  | A stock board set up as recommended scores 100. |
| `test_sysscore.py` | `test_the_board_from_its_reports` |  |  | The stock report alone: no disk speed, no ACPI fix and the mitigations on. |
| `test_sysscore.py` | `test_upgrades_count_in_the_extended_score_only` |  |  | Upgrades count in the extended score only. |
| `test_sysscore.py` | `test_the_report_lines_stand_in_where_windows_has_no_answer` |  |  | The report lines stand in where windows has no answer. |
| `test_sysscore.py` | `test_nothing_measured` |  |  | Nothing measured. |
| `test_sysscore.py` | `test_a_drive_that_is_not_nvme_is_no_system_disk` |  |  | A drive that is not nvme is no system disk. |
| `test_sysscore.py` | `test_link_speed_reads_windows` |  |  | Link speed reads windows. |
| `test_sysscore.py` | `test_dialog_builds` |  |  | Dialog builds. |

## apps/clb

99 tests in 13 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_session` |  |  | A session. |
| `test_app_log.py` | `test_a_sign_in_that_fails` |  |  | A sign in that fails. |
| `test_app_log.py` | `test_a_sign_in_the_user_cancels_is_no_error` |  |  | A sign in the user cancels is no error. |
| `test_auth.py` | `test_start_sign_in_asks_for_a_code_with_the_xbox_scope` |  |  | Start sign in asks for a code with the xbox scope. |
| `test_auth.py` | `test_wait_for_sign_in_polls_until_the_code_was_entered` |  |  | Wait for sign in polls until the code was entered. |
| `test_auth.py` | `test_wait_for_sign_in_stops_on_an_error` |  |  | Wait for sign in stops on an error. |
| `test_auth.py` | `test_wait_for_sign_in_ends_when_the_code_runs_out_or_is_cancelled` |  |  | Wait for sign in ends when the code runs out or is cancelled. |
| `test_auth.py` | `test_the_refresh_token_is_kept_in_the_users_local_folder` |  |  | In %LOCALAPPDATA% (the user's own, not roaming), written whole, and gone after forget(). |
| `test_auth.py` | `test_not_after_reads_seven_digit_fractions` |  |  | Not after reads seven digit fractions. |
| `test_auth.py` | `test_the_chain_gives_the_web_token_with_the_gamertag` |  |  | The chain gives the web token with the gamertag. |
| `test_auth.py` | `test_tokens_are_reused_until_they_run_out` |  |  | Tokens are reused until they run out. |
| `test_auth.py` | `test_home_and_cloud_tokens_with_their_default_region` |  |  | Home and cloud tokens with their default region. |
| `test_auth.py` | `test_without_game_pass_the_cloud_is_the_free_to_play_games` |  |  | Without game pass the cloud is the free to play games. |
| `test_auth.py` | `test_no_cloud_at_all_is_said` |  |  | No cloud at all is said. |
| `test_auth.py` | `test_a_refused_refresh_token_signs_out` |  |  | A refused refresh token signs out. |
| `test_auth.py` | `test_a_new_refresh_token_from_microsoft_is_kept` |  |  | A new refresh token from microsoft is kept. |
| `test_auth.py` | `test_xsts_errors_are_said_plainly` |  |  | Xsts errors are said plainly. |
| `test_auth.py` | `test_the_transfer_token_for_a_session` |  |  | The transfer token for a session. |
| `test_auth.py` | `test_signing_in_replaces_the_account` |  |  | Signing in replaces the account. |
| `test_auth.py` | `test_no_connection_is_an_http_error_with_status_zero` |  |  | No connection is an http error with status zero. |
| `test_auth.py` | `test_xbox_token_without_claims_is_an_auth_error` |  |  | An XBOX token without claims is an auth error. |
| `test_channels.py` | `test_handshake_and_its_acknowledgement` |  |  | Handshake and its acknowledgement. |
| `test_channels.py` | `test_the_configuration_messages` |  |  | The configuration messages. |
| `test_channels.py` | `test_the_service_ends_the_stream` |  |  | The service ends the stream. |
| `test_channels.py` | `test_a_dialog_and_its_answer` |  |  | A dialog and its answer. |
| `test_channels.py` | `test_other_messages_are_left_alone` |  |  | Other messages are left alone. |
| `test_channels.py` | `test_control_messages` |  |  | Control messages. |
| `test_ice.py` | `test_local_candidates_of_the_first_section` |  |  | Local candidates of the first section. |
| `test_ice.py` | `test_teredo_addresses` |  |  | Teredo addresses. |
| `test_ice.py` | `test_remote_candidates_with_teredo` |  |  | Remote candidates with teredo. |
| `test_ice.py` | `test_the_answer_gets_the_candidates_once_in_every_section` |  |  | The answer gets the candidates once in every section. |
| `test_inputs.py` | `test_client_metadata_is_the_header_and_the_touch_points` |  |  | Client metadata is the header and the touch points. |
| `test_inputs.py` | `test_a_gamepad_report` |  |  | A gamepad report. |
| `test_inputs.py` | `test_axes_and_triggers_are_clamped` |  |  | Axes and triggers are clamped. |
| `test_inputs.py` | `test_metadata_and_gamepad_in_one_report` |  |  | Metadata and gamepad in one report. |
| `test_inputs.py` | `test_at_most_thirty_frames_the_newest` |  |  | At most thirty frames the newest. |
| `test_inputs.py` | `test_vibration_and_server_size_from_the_service` |  |  | Vibration and server size from the service. |
| `test_main_window.py` | `test_locale_name` |  |  | Locale name. |
| `test_main_window.py` | `test_signed_out_window` |  |  | Signed out window. |
| `test_main_window.py` | `test_the_info_symbol_says_what_the_app_does` |  |  | The info symbol says what the app does. |
| `test_main_window.py` | `test_signed_in_window_lists_consoles_and_games` |  |  | Signed in window lists consoles and games. |
| `test_main_window.py` | `test_find_a_game` |  |  | Find a game. |
| `test_main_window.py` | `test_a_refresh_keeps_what_was_chosen` |  |  | A refresh keeps what was chosen. |
| `test_main_window.py` | `test_buttons_follow_the_chosen_console` |  |  | Buttons follow the chosen console. |
| `test_main_window.py` | `test_wake` |  |  | Wake. |
| `test_main_window.py` | `test_streaming_a_console_with_remote_play_off_is_refused` |  |  | Streaming a console with remote play off is refused. |
| `test_main_window.py` | `test_streaming_opens_the_window_and_closing_it_frees_the_buttons` |  |  | Streaming opens the window and closing it frees the buttons. |
| `test_main_window.py` | `test_signing_in_with_a_code` |  |  | Signing in with a code. |
| `test_main_window.py` | `test_cancelling_the_sign_in` |  |  | Cancelling the sign in. |
| `test_main_window.py` | `test_an_unexpected_error_in_a_job_is_shown` |  |  | An unexpected error in a job is shown. |
| `test_main_window.py` | `test_sign_out` |  |  | Sign out. |
| `test_main_window.py` | `test_without_cloud_gaming_the_consoles_still_show` |  |  | Without cloud gaming the consoles still show. |
| `test_main_window.py` | `test_a_refused_sign_in_signs_out` |  |  | A refused sign in signs out. |
| `test_main_window.py` | `test_without_game_pass_the_cloud_page_says_why_the_list_is_short` |  |  | Without game pass the cloud page says why the list is short. |
| `test_main_window.py` | `test_the_controllers_are_the_streams_while_it_is_open` |  |  | The controllers are the streams while it is open. |
| `test_main_window.py` | `test_the_focus_comes_back_after_a_job` |  |  | The focus comes back after a job. |
| `test_main_window.py` | `test_the_menu_has_no_settings_of_its_own` |  |  | The menu has no settings of its own. |
| `test_main_window.py` | `test_no_word_is_cut_off` |  |  | No word is cut off. |
| `test_pads.py` | `test_the_first_pad_as_the_xbox_pad` |  |  | The first pad as the xbox pad. |
| `test_pads.py` | `test_pads_connected_later_and_taken_out` |  |  | Pads connected later and taken out. |
| `test_pads.py` | `test_rumble_goes_to_the_pad` |  |  | Rumble goes to the pad. |
| `test_pads.py` | `test_the_pads_leave_no_sdl_variables_behind` |  |  | What the app starts later must not get SDL's dummy drivers (the owner's machine, 22-11-2026). |
| `test_peer.py` | `test_codec_order_h264_main_first` |  |  | Codec order h264 main first. |
| `test_peer.py` | `test_stereo_sound` |  |  | Stereo sound. |
| `test_peer.py` | `test_a_whole_connection_with_a_stand_in_service` |  |  | A whole connection with a stand in service. |
| `test_privacy.py` | `test_console_ids_keep_their_last_four` |  |  | Console ids keep their last four. |
| `test_privacy.py` | `test_tokens_and_addresses_are_hidden` |  |  | Tokens and addresses are hidden. |
| `test_privacy.py` | `test_named_values_and_ordinary_text` |  |  | Named values and ordinary text. |
| `test_session.py` | `test_play_starts_a_home_session_with_the_console` |  |  | Play starts a home session with the console. |
| `test_session.py` | `test_play_starts_a_cloud_session_with_the_title` |  |  | Play starts a cloud session with the title. |
| `test_session.py` | `test_play_without_a_session_is_an_error` |  |  | Play without a session is an error. |
| `test_session.py` | `test_the_states_up_to_provisioned_with_the_queue_and_one_connect` |  |  | The states up to provisioned with the queue and one connect. |
| `test_session.py` | `test_a_failed_session_says_why` |  |  | A failed session says why. |
| `test_session.py` | `test_a_session_gone_or_cancelled_ends_the_wait` |  |  | A session gone or cancelled ends the wait. |
| `test_session.py` | `test_the_sdp_exchange_waits_for_the_answer` |  |  | The sdp exchange waits for the answer. |
| `test_session.py` | `test_an_exchange_error_is_said` |  |  | An exchange error is said. |
| `test_session.py` | `test_an_exchange_without_an_answer_gives_up` |  |  | An exchange without an answer gives up. |
| `test_session.py` | `test_the_ice_exchange` |  |  | The ice exchange. |
| `test_session.py` | `test_keepalive_and_stop` |  |  | Keepalive and stop. |
| `test_stream.py` | `test_state_texts` |  |  | State texts. |
| `test_stream.py` | `test_the_converter_keeps_only_the_newest_frame` |  |  | The converter keeps only the newest frame. |
| `test_stream.py` | `test_a_cloud_stream_from_start_to_the_persons_end` |  |  | A cloud stream from start to the persons end. |
| `test_stream.py` | `test_a_stream_that_cannot_start_says_why` |  |  | A stream that cannot start says why. |
| `test_stream.py` | `test_a_failed_session_is_ended_with_the_service` |  |  | A failed session is ended with the service. |
| `test_stream.py` | `test_stopping_while_the_session_starts_still_ends_it` |  |  | Stopping while the session starts still ends it. |
| `test_stream_window.py` | `test_merge_controller_and_keyboard` |  |  | Merge controller and keyboard. |
| `test_stream_window.py` | `test_the_pad_goes_to_the_stream` |  |  | The pad goes to the stream. |
| `test_stream_window.py` | `test_the_keyboard_as_a_pad` |  |  | The keyboard as a pad. |
| `test_stream_window.py` | `test_holding_view_and_menu_leaves` |  |  | Holding view and menu leaves. |
| `test_stream_window.py` | `test_ctrl_q_leaves` |  |  | Ctrl q leaves. |
| `test_stream_window.py` | `test_a_frame_drawn_is_reported` |  |  | A frame drawn is reported. |
| `test_stream_window.py` | `test_status_and_end` |  |  | Status and end. |
| `test_stream_window.py` | `test_dialogs_and_rumble` |  |  | Dialogs and rumble. |
| `test_stream_window.py` | `test_no_controller_source_leaves_the_keyboard` |  |  | No controller source leaves the keyboard. |
| `test_xbox.py` | `test_consoles_are_read_from_xbox_live` |  |  | Consoles are read from xbox live. |
| `test_xbox.py` | `test_a_console_that_is_on_needs_no_wake` |  |  | A console that is on needs no wake. |
| `test_xbox.py` | `test_wake_sends_the_power_command` |  |  | Wake sends the power command. |
| `test_xbox.py` | `test_cloud_titles_and_their_names_in_batches` |  |  | Cloud titles and their names in batches. |
| `test_xbox.py` | `test_catalogue_products_as_a_list_too` |  |  | Catalogue products as a list too. |

## apps/compute

16 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_an_unlocked_board` |  |  | An unlocked board. |
| `test_main_window.py` | `test_a_stock_board_shows_its_24` |  |  | A stock board shows its 24. |
| `test_main_window.py` | `test_an_unlocked_board_needs_no_file` |  |  | It showed only dashes until a file was chosen (owner, 31-12-2026). |
| `test_main_window.py` | `test_a_stock_board_without_a_file_only_has_the_number` |  |  | A stock board without a file only has the number. |
| `test_main_window.py` | `test_another_unlock_than_in_the_file` |  |  | Another unlock than in the file. |
| `test_main_window.py` | `test_no_driver_and_no_answer` |  |  | No driver and no answer. |
| `test_main_window.py` | `test_choosing_a_file` |  |  | Choosing a file. |
| `test_main_window.py` | `test_a_damaged_copy_is_said` |  |  | A damaged copy is said. |
| `test_results.py` | `test_what_the_file_says` |  |  | What the file says. |
| `test_results.py` | `test_masks_that_did_not_pass_together_are_no_unlock` |  |  | Masks that did not pass together are no unlock. |
| `test_results.py` | `test_a_changed_file_is_not_used` |  |  | A changed file is not used. |
| `test_results.py` | `test_other_files_are_not_used` |  |  | Other files are not used. |
| `test_results.py` | `test_what_the_driver_says` |  |  | What the driver says. |
| `test_results.py` | `test_the_app_changes_nothing_on_the_board` |  |  | No program, only core's read of the driver's store, and one file in the app's own folder. |

## apps/consoles

232 tests in 24 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_console_is_used_and_removed` |  |  | A console is used and removed. |
| `test_app_log.py` | `test_the_account_stays_out_of_it` |  |  | The account stays out of it. |
| `test_app_log.py` | `test_the_direct_stream` |  |  | The direct stream. |
| `test_consoles.py` | `test_store_round_trip_and_mode` |  |  | Store round trip and mode. |
| `test_consoles.py` | `test_put_replaces_the_same_console` |  |  | Put replaces the same console. |
| `test_consoles.py` | `test_remove` |  |  | Remove. |
| `test_consoles.py` | `test_a_broken_file_or_entry_is_skipped` |  |  | A broken file or entry is skipped. |
| `test_consoles.py` | `test_key_falls_back_to_the_mac` |  |  | Key falls back to the mac. |
| `test_consoles.py` | `test_account_id_forms` |  |  | Account id forms. |
| `test_consoles.py` | `test_bad_account_ids` |  |  | Bad account ids. |
| `test_consoles.py` | `test_account_id_round_trip` |  |  | Account id round trip. |
| `test_consoles.py` | `test_pins` |  |  | Pins. |
| `test_controller_test.py` | `test_the_controller_test` |  |  | The controller test. |
| `test_controller_test.py` | `test_without_a_controller` |  |  | Without a controller. |
| `test_controller_test.py` | `test_a_controller_that_is_not_sony` |  |  | A controller that is not sony. |
| `test_direct.py` | `test_find_console` |  |  | Find console. |
| `test_direct.py` | `test_a_console_that_is_on` |  |  | A console that is on. |
| `test_direct.py` | `test_a_console_in_rest_mode_is_woken` |  |  | A console in rest mode is woken. |
| `test_direct.py` | `test_a_console_that_stays_in_rest_mode` |  |  | A console that stays in rest mode. |
| `test_direct.py` | `test_a_console_at_another_address_is_found_by_its_host_id` |  |  | A console at another address is found by its host id. |
| `test_direct.py` | `test_a_console_that_does_not_answer` |  |  | A console that does not answer. |
| `test_direct.py` | `test_the_direct_stream` |  |  | The direct stream. |
| `test_direct.py` | `test_the_direct_stream_without_the_console` |  |  | The direct stream without the console. |
| `test_direct.py` | `test_run_with_an_unknown_console` |  |  | Run with an unknown console. |
| `test_direct.py` | `test_closing_waits_for_the_stream_to_close` |  |  | Closing waits for the stream to close. |
| `test_discovery.py` | `test_srch_packets_are_the_references` |  |  | Srch packets are the references. |
| `test_discovery.py` | `test_wakeup_packet_carries_the_key_as_a_number` |  |  | Wakeup packet carries the key as a number. |
| `test_discovery.py` | `test_wakeup_needs_a_usable_key` |  |  | Wakeup needs a usable key. |
| `test_discovery.py` | `test_parse_standby_ps5` |  |  | Parse standby ps5. |
| `test_discovery.py` | `test_parse_ready_ps4` |  |  | Parse ready ps4. |
| `test_discovery.py` | `test_target_from_system_version` |  |  | Target from system version. |
| `test_discovery.py` | `test_search_finds_a_ps5_through_its_own_port` |  |  | Search finds a ps5 through its own port. |
| `test_discovery.py` | `test_search_finds_a_ps4_in_rest_mode` |  |  | Search finds a ps4 in rest mode. |
| `test_discovery.py` | `test_search_with_nobody_there_returns_nothing` |  |  | Search with nobody there returns nothing. |
| `test_discovery.py` | `test_wake_sends_the_packet_to_the_console` |  |  | Wake sends the packet to the console. |
| `test_discovery.py` | `test_software_version_of_a_ps4` |  |  | Software version of a ps4. |
| `test_ffmpeg_pin.py` | `test_build_rs_names_the_pinned_ffmpeg` |  |  | Build rs names the pinned ffmpeg. |
| `test_ffmpeg_pin.py` | `test_the_pins` |  |  | The pins. |
| `test_gamepad.py` | `test_idle` |  |  | Idle. |
| `test_gamepad.py` | `test_buttons_as_the_reference_maps_them` |  |  | Buttons as the reference maps them. |
| `test_gamepad.py` | `test_axes` |  |  | Axes. |
| `test_gamepad.py` | `test_several_controllers_combine` |  |  | Several controllers combine. |
| `test_gamepad.py` | `test_touchpad_scaled_to_the_console` |  |  | Touchpad scaled to the console. |
| `test_gamepad.py` | `test_touch_ids_as_the_reference_gives_them` |  |  | Touch ids as the reference gives them. |
| `test_gamepad.py` | `test_reader_sends_each_change_once` |  |  | Reader sends each change once. |
| `test_gamepad.py` | `test_a_controller_that_comes_later_and_one_that_goes_while_held` |  |  | A controller that comes later and one that goes while held. |
| `test_gamepad.py` | `test_without_sdl_the_log_says_so` |  |  | Without sdl the log says so. |
| `test_gamepad.py` | `test_motion_as_the_reference_feeds_it` |  |  | Motion as the reference feeds it. |
| `test_gamepad.py` | `test_motion_of_the_first_controller_that_moves` |  |  | Motion of the first controller that moves. |
| `test_gamepad.py` | `test_reader_passes_the_motion_on` |  |  | Reader passes the motion on. |
| `test_gamepad.py` | `test_without_the_core_no_motion` |  |  | Without the core no motion. |
| `test_gamepad.py` | `test_motion_reset_makes_the_current_position_the_rest` |  |  | Motion reset makes the current position the rest. |
| `test_gamepad.py` | `test_reader_drives_the_controllers` |  |  | Reader drives the controllers. |
| `test_gamepad.py` | `test_reader_resets_the_motion` |  |  | Reader resets the motion. |
| `test_gamepad.py` | `test_steams_virtual_controller_only_when_alone` |  |  | Steams virtual controller only when alone. |
| `test_gamepad.py` | `test_steams_ignore_list_is_undone` |  |  | Steams ignore list is undone. |
| `test_gamepad.py` | `test_a_missing_library_is_a_gamepad_error` |  |  | A missing library is a gamepad error. |
| `test_gamepad.py` | `test_real_sdl_opens_and_closes` |  |  | Real sdl opens and closes. |
| `test_gamepad.py` | `test_player_experiment_keeps_the_second_controller_apart` |  |  | Player experiment keeps the second controller apart. |
| `test_genuine.py` | `test_the_owners_dualshock4_over_bluetooth` |  |  | The owners dualshock4 over bluetooth. |
| `test_genuine.py` | `test_the_build_date_is_read_in_english` |  |  | The month names come from a fixed English table, not from the window's locale (24-11-2026). |
| `test_genuine.py` | `test_over_usb_the_calibration_comes_in_the_other_order` |  |  | Over usb the calibration comes in the other order. |
| `test_genuine.py` | `test_what_a_copy_gets_wrong` |  |  | What a copy gets wrong. |
| `test_genuine.py` | `test_a_dualsense` |  |  | A dualsense. |
| `test_genuine.py` | `test_other_controllers_are_not_checked` |  |  | Other controllers are not checked. |
| `test_genuine.py` | `test_the_controller_is_found_by_the_path_sdl_gives` |  |  | The path in either case, the bus as Windows names it, and a refused report as None. |
| `test_history.py` | `test_store_adds_up_per_console_and_game` |  |  | Store adds up per console and game. |
| `test_history.py` | `test_store_skips_a_broken_entry` |  |  | Store skips a broken entry. |
| `test_history.py` | `test_duration` |  |  | Duration. |
| `test_history.py` | `test_tracker_credits_the_time_between_answers` |  |  | Tracker credits the time between answers. |
| `test_history.py` | `test_tracker_runs_beside_the_stream` |  |  | Tracker runs beside the stream. |
| `test_history.py` | `test_watch_stream_keeps_the_history` |  |  | Watch stream keeps the history. |
| `test_history.py` | `test_dialog_lists_newest_first_and_clears` |  |  | Dialog lists newest first and clears. |
| `test_main_window.py` | `test_opens_empty` |  |  | Opens empty. |
| `test_main_window.py` | `test_search_lists_both_consoles` |  |  | Search lists both consoles. |
| `test_main_window.py` | `test_an_unexpected_error_in_a_job_is_shown` |  |  | An unexpected error in a job is shown. |
| `test_main_window.py` | `test_search_at_an_address_is_remembered` |  |  | Search at an address is remembered. |
| `test_main_window.py` | `test_search_at_no_address` |  |  | Search at no address. |
| `test_main_window.py` | `test_register_needs_a_selection_and_valid_input` |  |  | Register needs a selection and valid input. |
| `test_main_window.py` | `test_register_stores_the_console` |  |  | Register stores the console. |
| `test_main_window.py` | `test_registered_consoles_are_loaded` |  |  | Registered consoles are loaded. |
| `test_main_window.py` | `test_a_console_with_a_new_address_is_updated` |  |  | A console with a new address is updated. |
| `test_main_window.py` | `test_personal_details_are_masked_until_shown` |  |  | Personal details are masked until shown. |
| `test_main_window.py` | `test_wake_test_and_rest` |  |  | Wake test and rest. |
| `test_main_window.py` | `test_stream_window` |  |  | Stream window. |
| `test_main_window.py` | `test_the_controllers_are_the_streams_while_it_runs` |  |  | The controllers are the streams while it runs. |
| `test_main_window.py` | `test_closing_the_main_window_stops_the_stream` |  |  | Closing the main window stops the stream. |
| `test_main_window.py` | `test_passcode_and_remove` |  |  | Passcode and remove. |
| `test_main_window.py` | `test_stream_settings_are_kept_with_the_console` |  |  | Stream settings are kept with the console. |
| `test_main_window.py` | `test_buttons_are_off_while_a_job_runs` |  |  | Buttons are off while a job runs. |
| `test_main_window.py` | `test_jobs_against_the_fake_console` |  |  | jobs.py end to end: registration and a test session against the fake console on localhost. |
| `test_main_window.py` | `test_find_account_id_fills_the_field` |  |  | Find account id fills the field. |
| `test_main_window.py` | `test_account_dialog` |  |  | Account dialog. |
| `test_main_window.py` | `test_account_dialog_takes_the_redirect_from_the_clipboard` |  |  | Account dialog takes the redirect from the clipboard. |
| `test_main_window.py` | `test_the_account_button_has_a_menu` |  |  | The account button has a menu. |
| `test_main_window.py` | `test_steam_ps_button_setting` |  |  | Steam ps button setting. |
| `test_main_window.py` | `test_steam_setting_hidden_without_steam` |  |  | Steam setting hidden without steam. |
| `test_main_window.py` | `test_controller_test_opens_from_the_window` |  |  | Controller test opens from the window. |
| `test_main_window.py` | `test_history_opens_from_the_window` |  |  | History opens from the window. |
| `test_main_window.py` | `test_add_to_steam` |  |  | Add to steam. |
| `test_main_window.py` | `test_remove_offers_to_remove_the_steam_entry` |  |  | Remove offers to remove the steam entry. |
| `test_main_window.py` | `test_console_box_shows_model_software_and_what_runs` |  |  | Console box shows model software and what runs. |
| `test_main_window.py` | `test_the_window_is_cores_full_screen_template` |  |  | Three pages, the menu with the app's own settings, and A on a registered console streams it. |
| `test_main_window.py` | `test_the_focus_comes_back_after_a_job` |  |  | The focus comes back after a job. |
| `test_main_window.py` | `test_no_word_is_cut_off` |  |  | At the smallest size a TV has, every button shows its words whole. |
| `test_main_window.py` | `test_the_log_names_the_account_and_the_pin_and_never_what_they_are` |  |  | The log names the account and the pin and never what they are. |
| `test_native.py` | `test_gkcrypt` |  |  | Gkcrypt. |
| `test_native.py` | `test_ecdh` |  |  | Ecdh. |
| `test_native.py` | `test_ecdh_both_sides_agree_and_bad_keys` |  |  | Ecdh both sides agree and bad keys. |
| `test_native.py` | `test_packet_mac_and_verify` |  |  | Packet mac and verify. |
| `test_native.py` | `test_av_parse` |  |  | Av parse. |
| `test_native.py` | `test_av_parse_refuses_short_and_unknown` |  |  | Av parse refuses short and unknown. |
| `test_native.py` | `test_congestion_and_key_state` |  |  | Congestion and key state. |
| `test_native.py` | `test_handshake_messages` |  |  | Handshake messages. |
| `test_native.py` | `test_data_and_ack` |  |  | Data and ack. |
| `test_native.py` | `test_v7_header` |  |  | V7 header. |
| `test_native.py` | `test_fec` |  |  | Fec. |
| `test_native.py` | `test_audio_decoder` |  |  | Audio decoder. |
| `test_native.py` | `test_decoder` |  |  | Decoder. |
| `test_native.py` | `test_orientation_tracker_matches_reference` |  |  | The tracker as the module gives it, against the reference's orientation.c (orientation_vectors.json). |
| `test_privacy.py` | `test_account_id_keeps_its_last_4` |  |  | Account id keeps its last 4. |
| `test_privacy.py` | `test_address_keeps_its_last_part` |  |  | Address keeps its last part. |
| `test_privacy.py` | `test_masker_hides_what_it_knows` |  |  | Masker hides what it knows. |
| `test_privacy.py` | `test_masker_hides_by_shape` |  |  | Masker hides by shape. |
| `test_privacy.py` | `test_name_mask_hides_the_length` |  |  | Name mask hides the length. |
| `test_psn.py` | `test_login_url_is_the_references` |  |  | Login url is the references. |
| `test_psn.py` | `test_code_from_the_pasted_address` |  |  | Code from the pasted address. |
| `test_psn.py` | `test_account_id_from_psn` |  |  | Account id from psn. |
| `test_psn.py` | `test_used_or_old_code` |  |  | Used or old code. |
| `test_psn.py` | `test_answer_without_account_id` |  |  | Answer without account id. |
| `test_psn.py` | `test_psn_unreachable` |  |  | Psn unreachable. |
| `test_psn.py` | `test_job` |  |  | Job. |
| `test_regist.py` | `test_register_with_the_console` |  |  | Register with the console. |
| `test_regist.py` | `test_wrong_pin_is_reported` |  |  | Wrong pin is reported. |
| `test_regist.py` | `test_wrong_account_is_reported` |  |  | Wrong account is reported. |
| `test_regist.py` | `test_no_console_at_the_address` |  |  | No console at the address. |
| `test_regist.py` | `test_payload_layout` |  |  | Payload layout. |
| `test_regist.py` | `test_request_header_is_the_references` |  |  | Request header is the references. |
| `test_regist.py` | `test_answer_without_keys_is_refused` |  |  | Answer without keys is refused. |
| `test_regist.py` | `test_account_id_must_have_8_bytes` |  |  | Account id must have 8 bytes. |
| `test_rpcrypt.py` | `test_session_crypto_matches_reference` |  |  | Session crypto matches reference. |
| `test_rpcrypt.py` | `test_regist_crypto_matches_reference` |  |  | Regist crypto matches reference. |
| `test_rpcrypt.py` | `test_the_vectors_cover_every_known_target` |  |  | The vectors cover every known target. |
| `test_rpcrypt.py` | `test_decrypt_undoes_encrypt_for_any_length` |  |  | Decrypt undoes encrypt for any length. |
| `test_rpcrypt.py` | `test_each_counter_gives_its_own_keystream` |  |  | Each counter gives its own keystream. |
| `test_rpcrypt.py` | `test_hmac_key_per_target` |  |  | Hmac key per target. |
| `test_rpcrypt.py` | `test_table_sizes` |  |  | Table sizes. |
| `test_rpcrypt.py` | `test_regist_key_offset_is_checked` |  |  | Regist key offset is checked. |
| `test_rpcrypt.py` | `test_bright_ambassador_uses_the_whole_nonce_range` |  |  | Bright ambassador uses the whole nonce range. |
| `test_senkusha.py` | `test_messages_match_reference` |  |  | Messages match reference. |
| `test_senkusha.py` | `test_console_answers_decode` |  |  | Console answers decode. |
| `test_senkusha.py` | `test_rtt_for_the_launch_spec` |  |  | Rtt for the launch spec. |
| `test_senkusha.py` | `test_full_run` |  |  | Full run. |
| `test_senkusha.py` | `test_mtu_search_finds_the_limits` |  |  | Mtu search finds the limits. |
| `test_senkusha.py` | `test_no_pongs` |  |  | No pongs. |
| `test_senkusha.py` | `test_no_client_mtu_answer` |  |  | No client mtu answer. |
| `test_senkusha.py` | `test_nothing_on_the_port` |  |  | Nothing on the port. |
| `test_session.py` | `test_session_starts_and_answers_heartbeats` |  |  | Session starts and answers heartbeats. |
| `test_session.py` | `test_version_mismatch_is_retried_with_the_consoles_version` |  |  | Version mismatch is retried with the consoles version. |
| `test_session.py` | `test_login_passcode_is_sent_when_asked` |  |  | Login passcode is sent when asked. |
| `test_session.py` | `test_login_passcode_missing` |  |  | Login passcode missing. |
| `test_session.py` | `test_wrong_login_passcode` |  |  | Wrong login passcode. |
| `test_session.py` | `test_unusual_session_id_gets_a_made_up_one` |  |  | Unusual session id gets a made up one. |
| `test_session.py` | `test_invalid_session_id_from_a_ps4` |  |  | Recorded from the owner's PS4 Pro: the length byte, then the text InvalidSessionId. |
| `test_session.py` | `test_goto_bed_reaches_the_console` |  |  | Goto bed reaches the console. |
| `test_session.py` | `test_no_console` |  |  | No console. |
| `test_session.py` | `test_frame_layout` |  |  | Frame layout. |
| `test_sound.py` | `test_reads_in_order_and_whole_samples` |  |  | Reads in order and whole samples. |
| `test_sound.py` | `test_empty_gives_silence_of_at_most_10_ms` |  |  | Empty gives silence of at most 10 ms. |
| `test_sound.py` | `test_piling_up_drops_the_oldest` |  |  | Piling up drops the oldest. |
| `test_sound.py` | `test_device_reads_the_buffer` |  |  | Device reads the buffer. |
| `test_sound.py` | `test_player_without_an_audio_output` |  |  | Player without an audio output. |
| `test_sound.py` | `test_audio_delay_holds_the_sound_back` |  |  | Audio delay holds the sound back. |
| `test_sound.py` | `test_player_takes_the_settings` |  |  | Player takes the settings. |
| `test_steam_settings.py` | `test_find_steam` |  |  | Find steam. |
| `test_steam_settings.py` | `test_read` |  |  | Read. |
| `test_steam_settings.py` | `test_write_keeps_the_rest_of_the_file` |  |  | Write keeps the rest of the file. |
| `test_steam_settings.py` | `test_change_while_steam_runs` |  |  | Change while steam runs. |
| `test_steam_settings.py` | `test_steam_that_does_not_close_changes_nothing` |  |  | Steam that does not close changes nothing. |
| `test_steam_settings.py` | `test_change_without_steam_running` |  |  | Change without steam running. |
| `test_steam_settings.py` | `test_job_says_what_happened` |  |  | Job says what happened. |
| `test_steam_shortcuts.py` | `test_the_entry_runs_the_programs_direct_start` |  |  | The entry runs the programs direct start. |
| `test_steam_shortcuts.py` | `test_the_job_writes_the_entry_with_its_art_and_takes_it_out` |  |  | The job writes the entry with its art and takes it out. |
| `test_steam_shortcuts.py` | `test_a_renamed_console_keeps_its_entry_and_the_other_games_stay` |  |  | A renamed console keeps its entry and the other games stay. |
| `test_steam_shortcuts.py` | `test_the_artwork_has_steams_sizes` |  |  | The artwork has steams sizes. |
| `test_steam_shortcuts.py` | `test_a_steam_without_users_is_said` |  |  | A steam without users is said. |
| `test_steam_shortcuts.py` | `test_steam_that_does_not_close_changes_nothing` |  |  | Steam that does not close changes nothing. |
| `test_stream.py` | `test_messages_match_reference` |  |  | Messages match reference. |
| `test_stream.py` | `test_console_messages_decode` |  |  | Console messages decode. |
| `test_stream.py` | `test_bad_protobuf_is_refused` |  |  | Bad protobuf is refused. |
| `test_stream.py` | `test_launch_spec_and_big_match_reference` |  |  | Launch spec and big match reference. |
| `test_stream.py` | `test_missing_native_core_says_what_to_do` |  |  | Missing native core says what to do. |
| `test_stream.py` | `test_a_core_without_decoder_is_noted` |  |  | A core without decoder is noted. |
| `test_stream.py` | `test_the_log_and_the_summary_say_what_decodes` |  |  | Direct3D 11 opens on a graphics driver without video decoding too; FFmpeg then decodes on the processor. |
| `test_stream.py` | `test_stream_connects_runs_and_closes` |  |  | Stream connects runs and closes. |
| `test_stream.py` | `test_controller_buttons_reach_the_console` |  |  | Controller buttons reach the console. |
| `test_stream.py` | `test_shoulders_right_stick_and_touchpad_reach_the_console` |  |  | Shoulders right stick and touchpad reach the console. |
| `test_stream.py` | `test_player_experiment_options` |  |  | Player experiment options. |
| `test_stream.py` | `test_player_experiment_marked_sends_the_second_controller_apart` |  |  | Player experiment marked sends the second controller apart. |
| `test_stream.py` | `test_player_experiment_packed_sends_two_states_in_one_packet` |  |  | Player experiment packed sends two states in one packet. |
| `test_stream.py` | `test_low_latency_opens_the_decoder_in_low_delay_mode` |  |  | Low latency opens the decoder in low delay mode. |
| `test_stream.py` | `test_rumble_and_pad_info_go_to_the_controllers` |  |  | Rumble and pad info go to the controllers. |
| `test_stream.py` | `test_motion_reaches_the_console` |  |  | Motion reaches the console. |
| `test_stream.py` | `test_lost_units_come_from_fec` |  |  | Lost units come from fec. |
| `test_stream.py` | `test_lost_frames_are_reported_to_the_console_and_a_key_frame_asked_for` |  |  | Lost frames are reported to the console and a key frame asked for. |
| `test_stream.py` | `test_late_and_lost_video_packets_are_counted_apart` |  |  | Late and lost video packets are counted apart. |
| `test_stream.py` | `test_simulated_loss_drops_video_packets_on_purpose` |  |  | Simulated loss drops video packets on purpose. |
| `test_stream.py` | `test_streaminfo_before_bang_is_kept` |  |  | Streaminfo before bang is kept. |
| `test_stream.py` | `test_wrong_signature_is_only_noted` |  |  | Wrong signature is only noted. |
| `test_stream.py` | `test_big_split_over_packets` |  |  | Big split over packets. |
| `test_stream.py` | `test_console_refuses_the_version` |  |  | Console refuses the version. |
| `test_stream.py` | `test_console_ends_the_stream` |  |  | Console ends the stream. |
| `test_stream.py` | `test_no_answer_on_the_stream_port` |  |  | No answer on the stream port. |
| `test_stream.py` | `test_stream_job_runs_session_and_stream` |  |  | jobs.test_stream end to end: the control connection (fake_console.py) and the stream (fake_stream.py). |
| `test_stream_options.py` | `test_defaults_are_the_presets` |  |  | Defaults are the presets. |
| `test_stream_options.py` | `test_chosen_values_and_the_ps4_limit` |  |  | Chosen values and the ps4 limit. |
| `test_stream_options.py` | `test_json_keeps_what_is_valid` |  |  | Json keeps what is valid. |
| `test_stream_options.py` | `test_kept_with_the_console` |  |  | Kept with the console. |
| `test_stream_options.py` | `test_the_stream_asks_for_the_settings` |  |  | The stream asks for the settings. |
| `test_stream_options.py` | `test_dialog_shows_and_returns_the_settings` |  |  | Dialog shows and returns the settings. |
| `test_stream_view.py` | `test_colours_planes_and_orientation` |  |  | Colours planes and orientation. |
| `test_stream_view.py` | `test_full_range_bt601` |  |  | Full range bt601. |
| `test_stream_view.py` | `test_wide_picture_is_letterboxed` |  |  | Wide picture is letterboxed. |
| `test_stream_view.py` | `test_letterbox_arithmetic` |  |  | Letterbox arithmetic. |
| `test_stream_view.py` | `test_window_takes_pictures_and_ends_the_stream_on_close` |  |  | Window takes pictures and ends the stream on close. |
| `test_stream_view.py` | `test_pointer_hides_over_a_still_picture_and_comes_back_when_moved` |  |  | Pointer hides over a still picture and comes back when moved. |
| `test_video.py` | `test_planes_of_both_formats` |  |  | Planes of both formats. |
| `test_video.py` | `test_wrong_sizes_and_formats_are_refused` |  |  | Wrong sizes and formats are refused. |
| `test_video.py` | `test_matrix_follows_the_stream_or_the_size` |  |  | Matrix follows the stream or the size. |
| `test_video.py` | `test_limited_range_black_white_and_grey` |  |  | Limited range black white and grey. |
| `test_video.py` | `test_primaries_of_bt709` |  |  | Primaries of bt709. |
| `test_video.py` | `test_slot_keeps_only_the_newest` |  |  | Slot keeps only the newest. |

## apps/controller

170 tests in 13 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_controller_that_comes_and_goes` |  |  | A controller that comes and goes. |
| `test_app_log.py` | `test_a_controller_that_cannot_be_read` |  |  | A controller that cannot be read. |
| `test_app_log.py` | `test_the_firmware` |  |  | The firmware. |
| `test_app_log.py` | `test_turn_off_and_the_settings` |  |  | Turn off and the settings. |
| `test_controller.py` | `test_parse_info_as_hid_playstation_reads_it` |  |  | Parse info as hid playstation reads it. |
| `test_controller.py` | `test_parse_info_refuses_another_report` |  |  | Parse info refuses another report. |
| `test_controller.py` | `test_find_the_edge_on_usb` |  |  | Find the edge on usb. |
| `test_controller.py` | `test_find_a_dualsense_over_bluetooth_and_lists_usb_first` |  |  | Find a dualsense over bluetooth and lists usb first. |
| `test_controller.py` | `test_find_skips_other_devices_and_other_parts_of_the_controller` |  |  | Find skips other devices and other parts of the controller. |
| `test_controller.py` | `test_find_nothing` |  |  | Find nothing. |
| `test_controller.py` | `test_the_battery_as_hid_playstation_reads_it` |  |  | The battery as hid playstation reads it. |
| `test_controller.py` | `test_vibration_version_2_from_firmware_2_21_and_on_every_edge` |  |  | Vibration version 2 from firmware 2 21 and on every edge. |
| `test_drawing.py` | `test_paints_and_lights_parts` |  |  | Paints and lights parts. |
| `test_drawing.py` | `test_the_back_buttons_only_on_the_edge` |  |  | The back buttons only on the edge. |
| `test_drawing.py` | `test_a_pressed_button_lights_and_lets_go` |  |  | A pressed button lights and lets go. |
| `test_drawing.py` | `test_a_pressed_face_button_takes_its_own_colour` |  |  | A pressed face button takes its own colour. |
| `test_drawing.py` | `test_a_pulled_trigger_fills_and_a_pushed_stick_lights` |  |  | A pulled trigger fills and a pushed stick lights. |
| `test_drawing.py` | `test_the_light_bar_shows_its_colour` |  |  | The light bar shows its colour. |
| `test_drawing.py` | `test_an_unknown_part_is_an_error` |  |  | An unknown part is an error. |
| `test_drawing.py` | `test_the_cable_comes_down_into_the_port_and_stays_a_moment` |  |  | The cable comes down into the port and stays a moment. |
| `test_drawing.py` | `test_animations_run_only_while_needed` |  |  | Animations run only while needed. |
| `test_drawing.py` | `test_the_dpad_is_white_with_black_borders_and_gaps` |  |  | The dpad is white with black borders and gaps. |
| `test_drawing.py` | `test_each_part_is_named_where_it_is_drawn` |  |  | Each part is named where it is drawn. |
| `test_drawing.py` | `test_the_plain_dualsense_has_no_fn_or_back_buttons` |  |  | The plain dualsense has no fn or back buttons. |
| `test_drawing.py` | `test_the_tooltip_follows_the_mouse` |  |  | The tooltip follows the mouse. |
| `test_drawing.py` | `test_the_player_indicator_is_a_part` |  |  | The player indicator is a part. |
| `test_editor.py` | `test_untouched_it_gives_back_what_it_was_opened_with` |  |  | Untouched it gives back what it was opened with. |
| `test_editor.py` | `test_changes_come_back_as_settings` |  |  | Changes come back as settings. |
| `test_editor.py` | `test_a_level_it_knows_shows_and_the_back_buttons_are_no_targets` |  |  | A level it knows shows and the back buttons are no targets. |
| `test_editor.py` | `test_it_will_not_save_what_the_controller_cannot_hold` |  |  | It will not save what the controller cannot hold. |
| `test_feedback.py` | `test_rumble_over_usb_as_hid_playstation_sends_it` |  |  | Rumble over usb as hid playstation sends it. |
| `test_feedback.py` | `test_rumble_version_2_sets_its_own_flag` |  |  | Rumble version 2 sets its own flag. |
| `test_feedback.py` | `test_rumble_over_bluetooth_with_its_crc` |  |  | Rumble over bluetooth with its crc. |
| `test_feedback.py` | `test_rumble_plays_and_stops_the_motors_when_closed` |  |  | Rumble plays and stops the motors when closed. |
| `test_feedback.py` | `test_rumble_closes_even_when_the_controller_left` |  |  | Rumble closes even when the controller left. |
| `test_feedback.py` | `test_the_vibration_test_runs_left_then_right` |  |  | The vibration test runs left then right. |
| `test_feedback.py` | `test_the_light_bar_over_usb` |  |  | The light bar over usb. |
| `test_feedback.py` | `test_the_light_bar_over_bluetooth_with_its_crc` |  |  | The light bar over bluetooth with its crc. |
| `test_feedback.py` | `test_set_lightbar_writes_one_report_and_closes` |  |  | Set lightbar writes one report and closes. |
| `test_feedback.py` | `test_parse_colour` |  |  | Parse colour. |
| `test_firmware.py` | `test_latest_reads_sonys_list` |  |  | Latest reads sonys list. |
| `test_firmware.py` | `test_latest_says_when_the_list_is_unusable` |  |  | Latest says when the list is unusable. |
| `test_firmware.py` | `test_latest_says_when_the_server_cannot_be_reached` |  |  | Latest says when the server cannot be reached. |
| `test_firmware.py` | `test_header` |  |  | Header. |
| `test_firmware.py` | `test_header_refuses_other_files` |  |  | Header refuses other files. |
| `test_firmware.py` | `test_problem_accepts_the_newer_image` |  |  | Problem accepts the newer image. |
| `test_firmware.py` | `test_problem_refuses` |  |  | Problem refuses. |
| `test_firmware.py` | `test_known_images_by_sha256` |  |  | Known images by sha256. |
| `test_firmware.py` | `test_download_checks_and_keeps_the_image` |  |  | Download checks and keeps the image. |
| `test_firmware.py` | `test_download_refuses_another_version` |  |  | Download refuses another version. |
| `test_firmware.py` | `test_download_says_when_it_fails` |  |  | Download says when it fails. |
| `test_firmware.py` | `test_folder_is_in_the_apps_data` |  |  | Folder is in the apps data. |
| `test_idle.py` | `test_what_counts_as_use` |  |  | What counts as use. |
| `test_idle.py` | `test_a_controller_on_bluetooth_is_switched_off_after_the_minutes_unused` |  |  | A controller on bluetooth is switched off after the minutes unused. |
| `test_idle.py` | `test_on_the_cable_it_is_left_alone` |  |  | On the cable it is left alone. |
| `test_idle.py` | `test_off_reads_nothing_and_closes_what_it_read` |  |  | Off reads nothing and closes what it read. |
| `test_idle.py` | `test_a_failed_switch_off_is_logged_and_tried_again_after_another_wait` |  |  | A failed switch off is logged and tried again after another wait. |
| `test_idle.py` | `test_without_its_address_nothing_is_asked_of_bluetooth` |  |  | Without its address nothing is asked of bluetooth. |
| `test_idle.py` | `test_a_controller_that_leaves_is_let_go` |  |  | A controller that leaves is let go. |
| `test_idle.py` | `test_the_log_says_what_the_watch_does_with_a_controller` |  |  | Each controller that came, whether it answered the question for its full reports, and one that stopped answering while Windows still lists it: the watch opens it again. |
| `test_idle.py` | `test_off_is_said_once_in_the_log` |  |  | Off is said once in the log. |
| `test_idle.py` | `test_reports_tell_use_from_rest` |  |  | Reports tell use from rest. |
| `test_idle.py` | `test_several_controllers_each_have_their_own_wait` |  |  | Several controllers each have their own wait. |
| `test_idle.py` | `test_the_last_used_times_go_to_the_state_file_for_the_window` |  |  | The last used times go to the state file for the window. |
| `test_idle.py` | `test_while_steam_runs_a_game_the_controllers_stay_on` |  |  | A game Steam runs keeps every controller on, used or not; the wait starts over when it ends. |
| `test_idle.py` | `test_a_game_is_known_by_the_number_steam_names` |  |  | A game is known by the number steam names. |
| `test_idle.py` | `test_read_state_without_the_watch` |  |  | Read state without the watch. |
| `test_idle.py` | `test_the_watch_runs_once_and_the_window_sees_it` |  |  | With a lock of its own: an installed app's watch may run on this computer. |
| `test_idle.py` | `test_a_step_that_fails_is_logged_and_tried_again` |  |  | On Bazzite systemd starts the service again; on Windows the watch goes on by itself. |
| `test_inputs.py` | `test_the_owners_edge_at_rest` |  |  | The owners edge at rest. |
| `test_inputs.py` | `test_every_button_and_the_hat` |  |  | Every button and the hat. |
| `test_inputs.py` | `test_sticks_and_triggers` |  |  | Sticks and triggers. |
| `test_inputs.py` | `test_bluetooth_has_one_byte_more_in_front` |  |  | Bluetooth has one byte more in front. |
| `test_inputs.py` | `test_other_reports_are_skipped` |  |  | Other reports are skipped. |
| `test_inputs.py` | `test_the_battery_from_the_status_byte` |  |  | The battery from the status byte. |
| `test_inputs.py` | `test_the_reader_gives_the_newest_reading_and_the_battery` |  |  | The reader gives the newest reading and the battery. |
| `test_inputs.py` | `test_the_reader_notices_a_controller_that_left` |  |  | The reader notices a controller that left. |
| `test_inputs.py` | `test_the_edges_active_profile` |  |  | Byte 49 of the USB report, as the owner's Edge sent it (23-10-2026): 0x1c on Fn + Triangle, 0x2c on Square. |
| `test_main.py` | `test_info` |  |  | Info. |
| `test_main.py` | `test_info_without_a_controller` |  |  | Info without a controller. |
| `test_main.py` | `test_info_without_a_battery_report` |  |  | Info without a battery report. |
| `test_main.py` | `test_info_when_the_controller_cannot_be_read` |  |  | Info when the controller cannot be read. |
| `test_main_window.py` | `test_no_controller` |  |  | No controller. |
| `test_main_window.py` | `test_an_edge_with_an_update_waiting` |  |  | An edge with an update waiting. |
| `test_main_window.py` | `test_the_battery_is_orange_when_low_and_says_when_it_charges` |  |  | The battery is orange when low and says when it charges. |
| `test_main_window.py` | `test_no_check_at_start_when_switched_off_or_recent` |  |  | No check at start when switched off or recent. |
| `test_main_window.py` | `test_the_check_at_start_is_switched_with_its_button` |  |  | The check at start is switched with its button. |
| `test_main_window.py` | `test_the_day_of_the_last_check` |  |  | The day of the last check. |
| `test_main_window.py` | `test_up_to_date` |  |  | Up to date. |
| `test_main_window.py` | `test_a_failed_check_is_shown` |  |  | A failed check is shown. |
| `test_main_window.py` | `test_a_dualsense_over_bluetooth` |  |  | A dualsense over bluetooth. |
| `test_main_window.py` | `test_on_bluetooth_and_up_to_date_the_cable_is_not_mentioned` |  |  | On bluetooth and up to date the cable is not mentioned. |
| `test_main_window.py` | `test_a_controller_that_cannot_be_read` |  |  | A controller that cannot be read. |
| `test_main_window.py` | `test_update_downloads_backs_up_and_sends` |  |  | Update downloads backs up and sends. |
| `test_main_window.py` | `test_update_with_the_image_kept_names_its_check` |  |  | Update with the image kept names its check. |
| `test_main_window.py` | `test_a_failed_update_is_shown` |  |  | A failed update is shown. |
| `test_main_window.py` | `test_an_unexpected_error_in_a_job_is_shown` |  |  | An unexpected error in a job is shown. |
| `test_main_window.py` | `test_update_asks_first_while_another_program_holds_the_controller` |  |  | Update asks first while another program holds the controller. |
| `test_main_window.py` | `test_the_window_stays_open_while_an_update_runs` |  |  | The window stays open while an update runs. |
| `test_main_window.py` | `test_use_a_file_refuses_one_for_another_controller` |  |  | Use a file refuses one for another controller. |
| `test_main_window.py` | `test_use_a_file` |  |  | Use a file. |
| `test_main_window.py` | `test_reads_again_when_the_controller_comes_back` |  |  | Reads again when the controller comes back. |
| `test_main_window.py` | `test_two_controllers_have_a_button_each` |  |  | Two controllers have a button each. |
| `test_main_window.py` | `test_backup_by_hand` |  |  | Backup by hand. |
| `test_main_window.py` | `test_the_introduction_once_after_the_first_controller` |  |  | The introduction once after the first controller. |
| `test_main_window.py` | `test_the_introduction_of_a_dualsense_ends_with_its_battery` |  |  | The introduction of a dualsense ends with its battery. |
| `test_main_window.py` | `test_the_cable_moves_only_while_it_is_looked_at` |  |  | The cable moves only while it is looked at. |
| `test_main_window.py` | `test_nothing_is_read_while_another_window_has_the_focus` |  |  | Nothing is read while another window has the focus. |
| `test_main_window.py` | `test_the_input_is_read_only_for_the_pages_that_follow_it` |  |  | The input is read only for the pages that follow it. |
| `test_main_window.py` | `test_a_controller_that_leaves_shows_connect_again` |  |  | A controller that leaves shows connect again. |
| `test_main_window.py` | `test_the_page_waits_for_the_controller_after_an_update` |  |  | The page waits for the controller after an update. |
| `test_main_window.py` | `test_a_chosen_profile_lights_what_it_sets` |  |  | A chosen profile lights what it sets. |
| `test_main_window.py` | `test_a_profiles_caption_says_what_sets_it_apart` |  |  | A profiles caption says what sets it apart. |
| `test_main_window.py` | `test_the_drawing_follows_the_controller_on_the_main_page` |  |  | The drawing follows the controller on the main page. |
| `test_main_window.py` | `test_a_controller_that_leaves_while_read_stops_the_reading` |  |  | A controller that leaves while read stops the reading. |
| `test_main_window.py` | `test_choose_a_light_bar_colour` |  |  | Choose a light bar colour. |
| `test_main_window.py` | `test_a_light_bar_that_cannot_be_set_says_so` |  |  | A light bar that cannot be set says so. |
| `test_main_window.py` | `test_the_vibration_test_runs_each_motor_with_the_drawing_shaking` |  |  | The vibration test runs each motor with the drawing shaking. |
| `test_main_window.py` | `test_the_update_shows_data_flowing` |  |  | The update shows data flowing. |
| `test_main_window.py` | `test_the_light_bars_menu` |  |  | The light bars menu. |
| `test_main_window.py` | `test_every_button_says_what_it_does` |  |  | Every button says what it does. |
| `test_main_window.py` | `test_the_firmware_box_shows_the_kept_files_sha256_check` |  |  | The firmware box shows the kept files sha256 check. |
| `test_main_window.py` | `test_a_known_file_is_named_as_such` |  |  | A known file is named as such. |
| `test_main_window.py` | `test_the_info_sheet_shows_what_the_controller_reports` |  |  | The info sheet shows what the controller reports. |
| `test_main_window.py` | `test_turn_off_only_over_bluetooth` |  |  | Turn off only over bluetooth. |
| `test_main_window.py` | `test_turn_off_that_fails_says_what_to_do` |  |  | Turn off that fails says what to do. |
| `test_main_window.py` | `test_everything_fits_in_a_low_window` |  |  | Everything fits in a low window. |
| `test_main_window.py` | `test_the_actions_follow_the_chosen_profile_but_not_on_the_default` |  |  | The actions follow the chosen profile but not on the default. |
| `test_main_window.py` | `test_over_bluetooth_the_profiles_cannot_be_changed` |  |  | Over bluetooth the profiles cannot be changed. |
| `test_main_window.py` | `test_create_starts_from_the_default_backs_up_and_writes` |  |  | Create starts from the default backs up and writes. |
| `test_main_window.py` | `test_edit_keeps_the_profiles_own_bytes` |  |  | Edit keeps the profiles own bytes. |
| `test_main_window.py` | `test_a_cancelled_editor_writes_nothing` |  |  | A cancelled editor writes nothing. |
| `test_main_window.py` | `test_clear_asks_backs_up_and_empties` |  |  | Clear asks backs up and empties. |
| `test_main_window.py` | `test_a_write_the_controller_refuses_says_so_with_the_backup` |  |  | A write the controller refuses says so with the backup. |
| `test_main_window.py` | `test_the_active_profile_is_marked_and_follows_fn` |  |  | The active profile is marked and follows fn. |
| `test_main_window.py` | `test_the_report_rate_in_its_box` |  |  | The report rate in its box. |
| `test_main_window.py` | `test_the_idle_choice_is_saved_for_the_watch` |  |  | The idle choice is saved for the watch. |
| `test_main_window.py` | `test_the_off_box_counts_down_while_the_watch_runs` |  |  | The off box counts down while the watch runs. |
| `test_main_window.py` | `test_on_the_cable_the_off_box_says_cable` |  |  | On the cable the off box says cable. |
| `test_profiles.py` | `test_the_owners_default_profile` |  |  | The owners default profile. |
| `test_profiles.py` | `test_an_empty_slot` |  |  | An empty slot. |
| `test_profiles.py` | `test_a_profile_with_curves_triggers_and_remapped_buttons` |  |  | A profile with curves triggers and remapped buttons. |
| `test_profiles.py` | `test_a_changed_byte_fails_the_checksum` |  |  | A changed byte fails the checksum. |
| `test_profiles.py` | `test_read_asks_for_the_twelve_reports_in_order` |  |  | Read asks for the twelve reports in order. |
| `test_profiles.py` | `test_backup_keeps_the_reports` |  |  | Backup keeps the reports. |
| `test_profiles.py` | `test_backup_path` |  |  | Backup path. |
| `test_profiles.py` | `test_changed_parts` |  |  | Changed parts. |
| `test_profiles.py` | `test_settings_of_the_default_profile_keep_its_curve_points` |  |  | Settings of the default profile keep its curve points. |
| `test_profiles.py` | `test_the_owners_write_test_as_built_by_the_app` |  |  | The reports the owner's Edge took on 23-10-2026: the default profile renamed "Write test" in Fn + Square, with the per-report CRCs the test script printed. |
| `test_profiles.py` | `test_build_puts_every_setting_in_and_keeps_the_rest` |  |  | Build puts every setting in and keeps the rest. |
| `test_profiles.py` | `test_curve_points_follow_the_tables` |  |  | Curve points follow the tables. |
| `test_profiles.py` | `test_build_refuses_what_the_controller_cannot_hold` |  |  | Build refuses what the controller cannot hold. |
| `test_profiles.py` | `test_write_reads_back_and_clear_empties` |  |  | Write reads back and clear empties. |
| `test_profiles.py` | `test_the_default_profile_is_never_written_or_cleared` |  |  | The default profile is never written or cleared. |
| `test_profiles.py` | `test_a_write_the_controller_does_not_keep_is_an_error` |  |  | A write the controller does not keep is an error. |
| `test_specs.py` | `test_every_fact_has_an_official_source` |  |  | Every fact has an official source. |
| `test_specs.py` | `test_the_edges_facts_as_sony_gives_them` |  |  | The edges facts as sony gives them. |
| `test_specs.py` | `test_no_facts_for_the_plain_dualsense_without_a_source` |  |  | No facts for the plain dualsense without a source. |
| `test_specs.py` | `test_the_parts_out_of_the_drawing` |  |  | The parts out of the drawing. |
| `test_specs.py` | `test_the_sheet_numbers_its_sources` |  |  | The sheet numbers its sources. |
| `test_specs.py` | `test_the_sheet_of_a_model_without_facts_says_so` |  |  | The sheet of a model without facts says so. |
| `test_updater.py` | `test_sends_header_image_verify_and_finalize_in_57_byte_pieces` |  |  | Sends header image verify and finalize in 57 byte pieces. |
| `test_updater.py` | `test_waits_while_busy_and_asks_again` |  |  | Waits while busy and asks again. |
| `test_updater.py` | `test_a_start_answered_with_retry_goes_on_as_dualsense_updater_rs_does` |  |  | A start answered with retry goes on as dualsense updater rs does. |
| `test_updater.py` | `test_stops_at_an_error_and_never_finalizes` |  |  | Stops at an error and never finalizes. |
| `test_updater.py` | `test_stops_when_the_controller_stays_busy` |  |  | Stops when the controller stays busy. |
| `test_updater.py` | `test_a_status_for_another_step_is_an_error` |  |  | A status for another step is an error. |
| `test_updater.py` | `test_a_controller_that_leaves_is_an_error` |  |  | A controller that leaves is an error. |
| `test_updater.py` | `test_a_controller_that_restarts_at_finalize_is_fine` |  |  | A controller that restarts at finalize is fine. |
| `test_updater.py` | `test_refuses_an_image_shorter_than_its_header` |  |  | Refuses an image shorter than its header. |

## apps/cores

138 tests in 11 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_steps_as_administrator` |  |  | The steps as administrator. |
| `test_app_log.py` | `test_the_elevated_copy_says_why_the_script_did_not_run` |  |  | The elevated copy says why the script did not run. |
| `test_app_log.py` | `test_a_scan` |  |  | A scan. |
| `test_app_log.py` | `test_an_attempt_is_in_the_log_before_its_load` |  |  | An attempt is in the log before its load. |
| `test_app_log.py` | `test_the_unlock_and_the_restart` |  |  | The unlock and the restart. |
| `test_app_log.py` | `test_a_note_is_in_the_log_once` |  |  | A note is in the log once. |
| `test_app_log.py` | `test_a_test_that_does_not_start` |  |  | A test that does not start. |
| `test_app_log.py` | `test_a_test_that_stops_and_one_that_ends` |  |  | A test that stops and one that ends. |
| `test_app_log.py` | `test_the_settings_and_the_shortcut` |  |  | The settings and the shortcut. |
| `test_app_log.py` | `test_a_results_file_that_cannot_be_read` |  |  | A results file that cannot be read. |
| `test_bisect.py` | `test_the_scan_reads_and_writes_nothing` |  |  | The scan reads and writes nothing. |
| `test_bisect.py` | `test_the_control_runs_every_round_in_one_start_and_offers_the_unlock` |  |  | The control runs every round in one start and offers the unlock. |
| `test_bisect.py` | `test_without_same_boot_one_attempt_per_start` |  |  | Without same boot one attempt per start. |
| `test_bisect.py` | `test_what_the_load_says_becomes_the_outcome` |  |  | What the load says becomes the outcome. |
| `test_bisect.py` | `test_hardware_error_events_fail_the_attempt` |  |  | Hardware error events fail the attempt. |
| `test_bisect.py` | `test_the_control_refuses_a_board_it_cant_test` |  |  | The control refuses a board it cant test. |
| `test_bisect.py` | `test_the_unlock_then_the_new_cores` |  |  | The unlock then the new cores. |
| `test_bisect.py` | `test_an_unlock_that_did_not_come_up_goes_back_to_the_control` |  |  | An unlock that did not come up goes back to the control. |
| `test_bisect.py` | `test_a_full_power_off_in_the_middle_stops_the_test` |  |  | A full power off in the middle stops the test. |
| `test_bisect.py` | `test_an_attempt_of_an_earlier_start_asks_what_happened` |  |  | An attempt of an earlier start asks what happened. |
| `test_bisect.py` | `test_a_stop_records_the_attempt_as_stopped` |  |  | A stop records the attempt as stopped. |
| `test_bisect.py` | `test_changed_settings_ask_first` |  |  | Changed settings ask first. |
| `test_bisect.py` | `test_a_busy_board_warns_first` |  |  | A busy board warns first. |
| `test_bisect.py` | `test_prime95_runs_in_a_folder_of_its_own` |  |  | -W comes before -t, or Prime95 keeps its files in its own folder. |
| `test_bisect.py` | `test_the_report_goes_to_the_desktop` |  |  | The report goes to the desktop. |
| `test_bisect.py` | `test_reset_deletes_the_results` |  |  | Reset deletes the results. |
| `test_bisect.py` | `test_a_wrong_command_line_is_refused` |  |  | A wrong command line is refused. |
| `test_cpu.py` | `test_the_cores_of_the_threads` |  |  | The owner's board unlocked: 16 threads, 2 per core. |
| `test_cpu.py` | `test_no_core_ids_count_as_not_read` |  |  | No core ids count as not read. |
| `test_cpu.py` | `test_the_temperature_comes_from_the_driver_itself` |  |  | Issue 313: the driver's hardware monitor is asked directly, without the driver's tool. |
| `test_cpu.py` | `test_whea_events_are_one_line_each` |  |  | Whea events are one line each. |
| `test_cpu.py` | `test_restart_says_when_windows_refused` |  |  | Restart says when windows refused. |
| `test_cpu.py` | `test_a_pinned_load_runs_on_its_threads_only` |  |  | A pinned load runs on its threads only. |
| `test_cpu.py` | `test_stop_ends_the_load` |  |  | Stop ends the load. |
| `test_cpu.py` | `test_a_missing_program_raises` |  |  | A missing program raises. |
| `test_engine.py` | `test_the_script_is_a_copy_of_the_pre_boot_programs` |  |  | board/install.ps1 is bc250-acpi-efi's, byte for byte: one script, tested once. |
| `test_engine.py` | `test_the_script_knows_every_action_the_app_runs` |  |  | The script knows every action the app runs. |
| `test_engine.py` | `test_every_word_of_the_program_has_its_text` |  |  | The status line's cores= takes the words of bc250_cores.h and main.c: each one is explained. |
| `test_engine.py` | `test_the_elevated_copy_runs_the_script_and_writes_its_output` |  |  | The elevated copy runs the script and writes its output. |
| `test_engine.py` | `test_the_elevated_copy_takes_only_its_own_actions_and_file` |  |  | EFI Bootloader's actions are not this app's: it never changes a boot entry. |
| `test_engine.py` | `test_the_elevated_command_from_a_checkout` |  |  | The elevated command from a checkout. |
| `test_engine.py` | `test_the_elevated_command_of_the_installed_program` |  |  | The elevated command of the installed program. |
| `test_engine.py` | `test_read_output_takes_utf8_and_the_consoles_code_page` |  |  | Read output takes utf8 and the consoles code page. |
| `test_engine.py` | `test_the_runner_gives_the_output_when_the_action_ended` |  |  | The runner gives the output when the action ended. |
| `test_engine.py` | `test_the_runner_says_when_the_prompt_was_declined` |  |  | The runner says when the prompt was declined. |
| `test_engine.py` | `test_the_runner_says_when_windows_did_not_start_the_action` |  |  | The runner says when windows did not start the action. |
| `test_engine.py` | `test_the_runner_takes_only_the_apps_actions` |  |  | The runner takes only the apps actions. |
| `test_engine.py` | `test_status_of_the_unlocked_board` |  |  | Status of the unlocked board. |
| `test_engine.py` | `test_status_before_the_switch` |  |  | Status before the switch. |
| `test_engine.py` | `test_status_with_the_guard_set` |  |  | Status with the guard set. |
| `test_engine.py` | `test_status_of_a_board_without_the_program` |  |  | The switch alone is there: nothing sends the unlock. |
| `test_engine.py` | `test_status_through_a_program_that_knows_no_unlock` |  |  | Status through a program that knows no unlock. |
| `test_engine.py` | `test_text_that_is_no_status` |  |  | Text that is no status. |
| `test_engine.py` | `test_the_mask_the_program_read_before_it_did_anything` |  |  | mask=before>after: 0x100 is the program's value for not read, as the program before the mask read gives it while cores.on is off. |
| `test_engine.py` | `test_the_window_says_what_the_program_did` |  |  | The window says what the program did. |
| `test_gate.py` | `test_verdicts` |  |  | Verdicts. |
| `test_gate.py` | `test_no_results` |  |  | No results. |
| `test_gate.py` | `test_no_results_shows_no_user_name` |  |  | No results shows no user name. |
| `test_gate.py` | `test_a_finished_clean_test_is_accepted` |  |  | A finished clean test is accepted. |
| `test_gate.py` | `test_rejections` |  |  | Rejections. |
| `test_gate.py` | `test_a_failing_core_rejects_the_whole_unlock` |  |  | A failing core rejects the whole unlock. |
| `test_gate.py` | `test_aborted_attempts_do_not_count` |  |  | Aborted attempts do not count. |
| `test_gate.py` | `test_notes_do_not_block` |  |  | Notes do not block. |
| `test_help_page.py` | `test_the_tests_help_becomes_a_page` |  |  | The tests help becomes a page. |
| `test_help_page.py` | `test_a_sentence_above_a_list_of_terms_is_its_paragraph` |  |  | 'For a longer, harsher burn-in ...' then --load: a paragraph and a table, not one run-on line. |
| `test_help_page.py` | `test_what_the_window_does_is_the_first_paragraph` |  |  | What the window does is the first paragraph. |
| `test_help_page.py` | `test_text_is_escaped_and_an_empty_help_says_so` |  |  | Text is escaped and an empty help says so. |
| `test_main_window.py` | `testing` |  |  | A test runs, as far as the window can tell. |
| `test_main_window.py` | `test_the_window_has_four_pages_and_eight_cores` |  |  | The window has four pages and eight cores. |
| `test_main_window.py` | `test_every_page_has_a_line_and_the_steps_page_says_what_to_do` |  |  | Every page has a line and the steps page says what to do. |
| `test_main_window.py` | `test_the_step_to_do_has_the_focus` |  |  | The step to do has the focus. |
| `test_main_window.py` | `test_the_focus_goes_to_stop_when_a_test_starts_and_back_to_the_step` |  |  | The focus goes to stop when a test starts and back to the step. |
| `test_main_window.py` | `test_the_help_shows_the_tests_own_text` |  |  | The help shows the tests own text. |
| `test_main_window.py` | `test_a_new_window_starts_at_the_scan` |  |  | The scan asks install.ps1 for bc250acpi.efi's status first, for the mask, then runs the test's scan. |
| `test_main_window.py` | `test_a_scan_shows_the_board_and_offers_the_test` |  |  | A scan shows the board and offers the test. |
| `test_main_window.py` | `test_what_blocks_the_test` |  |  | What blocks the test. |
| `test_main_window.py` | `test_without_a_mask_the_window_says_why` |  |  | Without a mask the window says why. |
| `test_main_window.py` | `test_cores_that_could_not_be_read_say_so` |  |  | Cores that could not be read say so. |
| `test_main_window.py` | `test_start_asks_once_then_tests_the_stock_cores` |  |  | Start asks once then tests the stock cores. |
| `test_main_window.py` | `test_cancel_starts_nothing` |  |  | Cancel starts nothing. |
| `test_main_window.py` | `test_with_restarts_the_window_comes_back` |  |  | With restarts the window comes back. |
| `test_main_window.py` | `test_a_started_test_keeps_its_own_settings` |  |  | A started test keeps its own settings. |
| `test_main_window.py` | `test_failed_stock_cores_stop_at_step_2` |  |  | Failed stock cores stop at step 2. |
| `test_main_window.py` | `test_passed_stock_cores_offer_the_unlock` |  |  | Passed stock cores offer the unlock. |
| `test_main_window.py` | `test_after_the_unlock_the_window_records_it_and_restarts` |  |  | After the unlock the window records it and restarts. |
| `test_main_window.py` | `test_stop_pauses_a_countdown` |  |  | Stop pauses a countdown. |
| `test_main_window.py` | `test_the_countdown_ends_in_the_restart` |  |  | The countdown ends in the restart. |
| `test_main_window.py` | `test_the_scripts_restart_question_is_answered_no` |  |  | The window restarts the board itself, after its countdown. |
| `test_main_window.py` | `test_a_paused_unlock_restart_offers_restart` |  |  | A paused unlock restart offers restart. |
| `test_main_window.py` | `test_cores_gone_after_a_power_off_offer_the_unlock_again` |  |  | Cores gone after a power off offer the unlock again. |
| `test_main_window.py` | `test_after_the_restart_the_window_removes_the_switch` |  |  | cores.on goes again at the first sign-in after the unlock, so a full power off brings back the stock cores. |
| `test_main_window.py` | `test_a_declined_removal_leaves_switch_off_as_the_thing_to_do` |  |  | A declined removal leaves switch off as the thing to do. |
| `test_main_window.py` | `test_after_the_restart_the_new_cores_are_next` |  |  | After the restart the new cores are next. |
| `test_main_window.py` | `test_the_new_cores_go_on_or_restart_first` |  |  | The new cores go on or restart first. |
| `test_main_window.py` | `test_after_a_sign_in_the_test_goes_on` |  |  | After a sign in the test goes on. |
| `test_main_window.py` | `test_a_power_off_during_the_test_turns_the_cores_on_again` |  |  | A power off during the test turns the cores on again. |
| `test_main_window.py` | `test_healthy_cores_can_be_installed` |  |  | Healthy cores can be installed. |
| `test_main_window.py` | `test_installed_with_all_cores_on_is_finished` |  |  | Installed with all cores on is finished. |
| `test_main_window.py` | `test_uninstall_removes_the_switch` |  |  | Uninstall removes the switch. |
| `test_main_window.py` | `test_a_failing_core_advises_the_stock_cores` |  |  | A failing core advises the stock cores. |
| `test_main_window.py` | `test_install_never_runs_with_a_failed_core` |  |  | Install never runs with a failed core. |
| `test_main_window.py` | `test_staying_stock_needs_a_power_off_then_is_finished` |  |  | Staying stock needs a power off then is finished. |
| `test_main_window.py` | `test_start_over_asks_then_deletes` |  |  | Start over asks then deletes. |
| `test_main_window.py` | `test_the_results_name_every_test` |  |  | The results name every test. |
| `test_main_window.py` | `test_the_tests_questions` |  |  | The tests questions. |
| `test_main_window.py` | `test_a_freeze_counts_unless_you_restarted_the_board` |  |  | The button with the focus, and Escape, record the crash: a missed crash would pass a bad core. |
| `test_main_window.py` | `test_accepted_warnings_are_asked_once` |  |  | Accepted warnings are asked once. |
| `test_main_window.py` | `test_the_live_attempt` |  |  | The live attempt. |
| `test_main_window.py` | `test_stop_ends_the_attempt` |  |  | Stop ends the attempt. |
| `test_main_window.py` | `test_quiet_between_attempts` |  |  | Quiet between attempts. |
| `test_main_window.py` | `test_closing_during_a_test_asks` |  |  | Closing during a test asks. |
| `test_main_window.py` | `test_the_output_page_shows_what_runs` |  |  | The output page shows what runs. |
| `test_main_window.py` | `test_the_settings_are_kept` |  |  | The settings are kept. |
| `test_main_window.py` | `test_a_setting_is_chosen_from_a_menu` |  |  | A setting is chosen from a menu. |
| `test_main_window.py` | `test_a_broken_setting_falls_back` |  |  | A broken setting falls back. |
| `test_main_window.py` | `test_all_cores_on_without_results_opens` |  |  | All 8 cores on and no results, as after Start over with the unlock installed: the window opens. |
| `test_main_window.py` | `test_every_step_has_one_thing_to_do` |  |  | Only the current step's button can be chosen. |
| `test_main_window.py` | `test_share_and_load` |  |  | No results: Share is off and Load is on. |
| `test_main_window.py` | `test_a_damaged_file_loads_nothing` |  |  | A damaged file loads nothing. |
| `test_options.py` | `test_defaults_are_the_tests_own` |  |  | Defaults are the tests own. |
| `test_options.py` | `test_every_switch_reaches_the_command_line` |  |  | Every switch reaches the command line. |
| `test_options.py` | `test_validation` |  |  | Validation. |
| `test_options.py` | `test_load_tools_are_the_tests` |  |  | Load tools are the tests. |
| `test_results.py` | `test_round_trip` |  |  | Round trip. |
| `test_results.py` | `test_the_switch_stays_with_the_board` |  |  | What the window knew of cores.on and its starts belongs to the Windows that ran the test, not to this one. |
| `test_results.py` | `test_boot_files_and_folders_stay_out` |  |  | Boot files and folders stay out. |
| `test_results.py` | `test_changed_file_loads_nothing` |  |  | Changed file loads nothing. |
| `test_results.py` | `test_path_outside_the_folder_loads_nothing` |  |  | Path outside the folder loads nothing. |
| `test_results.py` | `test_other_file_is_refused` |  |  | Other file is refused. |
| `test_results.py` | `test_the_file_is_made_in_the_apps_own_folder` |  |  | The file is made in the apps own folder. |
| `test_results.py` | `test_share_window` |  |  | Share window. |
| `test_resume.py` | `test_arm_and_disarm` |  |  | Arm and disarm. |
| `test_resume.py` | `test_the_shortcut_starts_the_same_app` |  |  | A release starts its own program; a checkout starts through core's checkout_start(). |
| `test_resume.py` | `test_restart_says_when_windows_refused` |  |  | Restart says when windows refused. |
| `test_session.py` | `test_a_session` |  |  | A session. |
| `test_session.py` | `test_stop_ends_the_test_through_its_stop_file` |  |  | Stop ends the test through its stop file. |
| `test_session.py` | `test_the_command_runs_this_app_with_bisect` |  |  | The command runs this app with bisect. |
| `test_session.py` | `test_the_real_test_answers_through_the_pipes` |  |  | pythonw has no console of its own: its output still reaches the window through the pipes. |

## apps/datstation

32 tests in 6 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_news_and_what_fails` |  |  | The news and what fails. |
| `test_app_log.py` | `test_a_damaged_file` |  |  | A damaged file. |
| `test_content.py` | `test_every_console_has_a_name_and_a_year` |  |  | Every console has a name and a year. |
| `test_content.py` | `test_the_text_of_a_console_is_escaped` |  |  | The text of a console is escaped. |
| `test_content.py` | `test_no_console_pictures_ship` |  |  | No console pictures ship. |
| `test_content.py` | `test_the_region_tables_are_square` |  |  | The region tables are square. |
| `test_main_window.py` | `test_the_pages_and_the_info_symbol` |  |  | The pages and the info symbol. |
| `test_main_window.py` | `test_a_console_tells_its_story_and_opens_pictures` |  |  | A console tells its story and opens pictures. |
| `test_main_window.py` | `test_a_version_says_what_changed` |  |  | A version says what changed. |
| `test_main_window.py` | `test_without_data_the_page_says_so` |  |  | Without data the page says so. |
| `test_main_window.py` | `test_the_region_codes` |  |  | The region codes. |
| `test_main_window.py` | `test_a_long_text_takes_the_focus_and_scrolls` |  |  | A long text takes the focus and scrolls. |
| `test_main_window.py` | `test_the_news` |  |  | The news. |
| `test_main_window.py` | `test_news_that_cannot_be_loaded` |  |  | News that cannot be loaded. |
| `test_main_window.py` | `test_a_launch_with_page_opens_that_page` |  |  | The portal's PlayStation News symbol starts DatStation with --page news; the open window takes it too. |
| `test_main_window.py` | `test_adding_to_steam_and_removing` |  |  | Adding to steam and removing. |
| `test_main_window.py` | `test_adding_without_the_program_says_so` |  |  | Adding without the program says so. |
| `test_main_window.py` | `test_the_question_says_that_a_running_steam_closes` |  |  | The question says that a running steam closes. |
| `test_main_window.py` | `test_without_steam_the_menu_does_not_name_it` |  |  | Without steam the menu does not name it. |
| `test_main_window.py` | `test_no_column_is_cut_off` |  |  | No column is cut off. |
| `test_news.py` | `test_the_feed_parses` |  |  | The feed parses. |
| `test_news.py` | `test_cleaning_and_dates` |  |  | Cleaning and dates. |
| `test_news.py` | `test_only_playstation_links_are_allowed` |  |  | Only playstation links are allowed. |
| `test_news.py` | `test_errors_are_sentences` |  |  | Errors are sentences. |
| `test_steam_shortcut.py` | `test_the_entry_and_recognising_it` |  |  | The entry and recognising it. |
| `test_steam_shortcut.py` | `test_add_update_and_remove_for_every_user` |  |  | Add update and remove for every user. |
| `test_steam_shortcut.py` | `test_the_artwork_has_steams_sizes` |  |  | The artwork has steams sizes. |
| `test_steam_shortcut.py` | `test_refusals` |  |  | Refusals. |
| `test_versions.py` | `test_every_shipped_file_loads` |  |  | Every shipped file loads. |
| `test_versions.py` | `test_the_three_shapes_and_bad_files` |  |  | The three shapes and bad files. |
| `test_versions.py` | `test_the_text_of_an_entry` |  |  | The text of an entry. |
| `test_versions.py` | `test_the_short_name_of_a_version` |  |  | The short name of a version. |

## apps/driver

50 tests in 8 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_logs_on_and_off` |  |  | The logs on and off. |
| `test_app_log.py` | `test_logs_that_go_off_by_themselves` |  |  | Logs that go off by themselves. |
| `test_app_log.py` | `test_why_the_logs_were_not_turned_on` |  |  | Why the logs were not turned on. |
| `test_app_log.py` | `test_the_elevated_copy_says_what_windows_said` |  |  | The elevated copy says what windows said. |
| `test_app_log.py` | `test_a_driver_that_cannot_be_read` |  |  | A driver that cannot be read. |
| `test_app_log.py` | `test_a_practice_says_that_it_is_one` |  |  | Nobody may read an install in the log that never was one. |
| `test_driver.py` | `test_the_right_driver_is_told_apart` |  |  | The right driver is told apart. |
| `test_driver.py` | `test_this_pc_answers` |  |  | This pc answers. |
| `test_driver_settings.py` | `test_the_settings_that_are_only_shown` |  |  | The settings that are only shown. |
| `test_driver_settings.py` | `test_the_words_of_the_board` |  |  | The words of the board. |
| `test_driver_settings.py` | `test_only_cus_this_board_ran_with` |  |  | Only cus this board ran with. |
| `test_driver_settings.py` | `test_what_the_app_does_not_offer` |  |  | What the app does not offer. |
| `test_driver_settings.py` | `test_a_change_and_its_undo` |  |  | A change and its undo. |
| `test_driver_settings.py` | `test_what_runs_is_written_down_once_per_start` |  |  | What runs is written down once per start. |
| `test_driver_settings.py` | `test_a_driver_that_says_no_keeps_what_was_set` |  |  | A driver that says no keeps what was set. |
| `test_driver_settings.py` | `test_nothing_changes_without_an_answer_or_a_record` |  |  | Nothing changes without an answer or a record. |
| `test_driver_settings.py` | `test_every_exit_code_has_words` |  |  | Every exit code has words. |
| `test_driver_settings.py` | `test_the_elevated_copy_opens_no_window` |  |  | The elevated copy opens no window. |
| `test_driver_settings.py` | `test_what_undo_needs_is_written_down_and_read_back` |  |  | The app's own Records, with a made-up registry in place of winreg: the other tests use a stand-in for Records. |
| `test_elevated_copy.py` | `test_the_elevated_copy_opens_no_window` |  |  | The elevated copy opens no window. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_is_the_suites_template` |  |  | The window is the suites template. |
| `test_main_window.py` | `test_the_boxes_show_the_driver` |  |  | The boxes show the driver. |
| `test_main_window.py` | `test_a_failed_reading_is_said` |  |  | A failed reading is said. |
| `test_main_window.py` | `test_the_logs_follow_the_registry` |  |  | The logs follow the registry. |
| `test_main_window.py` | `test_record_offers_the_times_and_asks_windows_once` |  |  | Record offers the times and asks windows once. |
| `test_main_window.py` | `test_what_went_wrong_is_said` |  |  | What went wrong is said. |
| `test_main_window.py` | `test_the_steps_never_change_what_was_read` |  |  | The steps never change what was read. |
| `test_main_window.py` | `test_a_no_does_nothing` |  |  | A no does nothing. |
| `test_main_window.py` | `test_the_way_back_is_practice_too` |  |  | The way back is practice too. |
| `test_mock.py` | `test_nothing_in_the_app_can_change_the_board` |  |  | The owner, 15 December 2026: the app never does a real install by accident. |
| `test_mock.py` | `test_the_settings_touch_three_settings_and_the_apps_own_key` |  |  | Only five names of the driver go to core's writer, which knows the rule of each, and one key of the app's own. |
| `test_mock.py` | `test_the_mock_imports_nothing_of_windows` |  |  | The mock imports nothing of windows. |
| `test_mock.py` | `test_an_install_and_a_removal` |  |  | An install and a removal. |
| `test_mock.py` | `test_a_repair_has_three_parts_with_a_restart_between_them` |  |  | A repair has three parts with a restart between them. |
| `test_mock.py` | `test_a_step_out_of_order_is_refused` |  |  | A step out of order is refused. |
| `test_mock.py` | `test_every_step_of_the_way_back_says_it_is_a_mock` |  |  | Every step of the way back says it is a mock. |
| `test_mock.py` | `test_going_back_needs_a_restore_point_and_restoring_a_backup` |  |  | Going back needs a restore point and restoring a backup. |
| `test_mock.py` | `test_the_limit_holds_the_second_restore_point_until_it_is_off` |  |  | The limit holds the second restore point until it is off. |
| `test_settings_page.py` | `test_the_settings_are_read_when_the_page_opens` |  |  | The settings are read when the page opens. |
| `test_settings_page.py` | `test_the_lowest_row_only_shows` |  |  | The lowest row only shows. |
| `test_settings_page.py` | `test_a_change_waits_for_the_restart_and_undo_takes_it_back` |  |  | A change waits for the restart and undo takes it back. |
| `test_settings_page.py` | `test_two_changes_and_the_value_that_is_set_already` |  |  | Two changes and the value that is set already. |
| `test_settings_page.py` | `test_a_no_changes_nothing` |  |  | A no changes nothing. |
| `test_settings_page.py` | `test_what_went_wrong_is_said` |  |  | What went wrong is said. |
| `test_settings_page.py` | `test_no_buttons_without_the_driver_or_an_answer` |  |  | No buttons without the driver or an answer. |
| `test_settings_page.py` | `test_a_board_that_ran_24_cus_only` |  |  | A board that ran 24 cus only. |
| `test_wiki_settings.py` | `test_the_number_in_the_text_is_right` |  |  | The number in the text is right. |
| `test_wiki_settings.py` | `test_the_wiki_has_the_settings_of_this_boards_driver` |  |  | Asked of the driver's own tool, which has the whole list. |

## apps/garbage

30 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_garbage.py` | `test_it_finds_the_full_places_largest_first` |  |  | It finds the full places largest first. |
| `test_garbage.py` | `test_only_dump_files_go_from_crashdumps` |  |  | Only dump files go from crashdumps. |
| `test_garbage.py` | `test_windows_error_reports_and_steams_dumps_only_where_they_are` |  |  | Windows error reports and steams dumps only where they are. |
| `test_garbage.py` | `test_the_development_caches_are_places` |  |  | uv's cache, VS Code's extension installers and each local CI's cache (owner, 13-12-2026). |
| `test_garbage.py` | `test_uvs_cache_is_where_its_variable_says` |  |  | Uvs cache is where its variable says. |
| `test_garbage.py` | `test_claudes_folder_is_never_a_place` |  |  | Claude Code's conversations are not garbage: no place is in its folder or holds it (owner, 19-12-2026). |
| `test_garbage.py` | `test_temp_keeps_what_is_new_and_what_clean_caches_looks_after` |  |  | Temp keeps what is new and what clean caches looks after. |
| `test_garbage.py` | `test_a_folder_with_one_new_file_stays` |  |  | A folder with one new file stays. |
| `test_garbage.py` | `test_no_link_or_junction_is_followed` |  |  | A link in a place is not one of its entries: deleting would reach outside it. |
| `test_garbage.py` | `test_the_recycle_bin_shows_with_any_file_in_it` |  |  | The recycle bin shows with any file in it. |
| `test_garbage.py` | `test_remove_empties_the_places_and_keeps_their_folders` |  |  | Remove empties the places and keeps their folders. |
| `test_garbage.py` | `test_remove_says_what_stayed` |  |  | Remove says what stayed. |
| `test_garbage.py` | `test_the_recycle_bin_is_emptied_through_the_shell` |  |  | The recycle bin is emptied through the shell. |
| `test_garbage.py` | `test_the_reminder_gives_the_total_and_a_line` |  |  | The reminder gives the total and a line. |
| `test_garbage.py` | `test_a_machine_without_any_of_the_places` |  |  | No CrashDumps, no WER folder, no pip, no Steam, an empty Recycle Bin: nothing to show, and no error. |
| `test_garbage.py` | `test_a_place_that_cannot_be_read_counts_as_nothing` |  |  | A place that cannot be read counts as nothing. |
| `test_garbage.py` | `test_without_steams_key_steam_is_not_looked_for` |  |  | Without steams key steam is not looked for. |
| `test_garbage.py` | `test_steam_where_its_key_says` |  |  | Steam in another folder or on another drive: the key names it, read only. |
| `test_garbage.py` | `test_pips_cache_where_pip_cache_dir_says` |  |  | Pips cache where pip cache dir says. |
| `test_garbage.py` | `test_it_tells_from_a_gigabyte_once_a_day` |  |  | It tells from a gigabyte once a day. |
| `test_garbage.py` | `test_the_hourly_check_speaks_from_a_gigabyte_on_and_not_every_hour` |  |  | The background check (core's hourly.py) says nothing below NOTIFY_FROM; from there on, how much and where, once a day or sooner when it grew by another GB. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_a_clean_machine` |  |  | A clean machine. |
| `test_main_window.py` | `test_every_row_is_checked_and_unchecking_keeps_a_place` |  |  | Every row is checked and unchecking keeps a place. |
| `test_main_window.py` | `test_the_first_row_has_the_focus_once_the_places_are_found` |  |  | The first row has the focus once the places are found. |
| `test_main_window.py` | `test_delete_asks_first_and_takes_only_what_is_checked` |  |  | Delete asks first and takes only what is checked. |
| `test_main_window.py` | `test_what_stayed_is_said` |  |  | What stayed is said. |
| `test_main_window.py` | `test_a_job_that_fails_leaves_the_window_usable` |  |  | A job that fails leaves the window usable. |
| `test_main_window.py` | `test_where_hides_the_user_folder` |  |  | Where hides the user folder. |

## apps/kytyps5

68 tests in 7 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_emulator.py` | `test_the_runtime_kytyps5_needs` |  |  | The runtime kytyps5 needs. |
| `test_emulator.py` | `test_the_pin_points_at_the_release` |  |  | The addresses follow the pinned build, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_zip_without_the_emulator_or_with_a_file_outside_it_is_refused` |  |  | A zip without the emulator or with a file outside it is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_kytys_command_names_the_build_in_use_and_its_log` |  |  | KytyPS5 keeps its saves in the folder it is started from: the play mode starts every build in one folder, the app's own, and has it write its log beside the app's. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_a_newer_kytyps5` |  |  | A newer kytyps5. |
| `test_emulator.py` | `test_kytyps5_running_and_its_end` |  |  | Kytyps5 running and its end. |
| `test_emulator.py` | `test_the_builds_on_github` |  |  | The version manager's list: the Windows zip of each release, with GitHub's SHA-256. |
| `test_games.py` | `test_a_game_is_read_from_its_param_json` |  |  | A game is read from its param json. |
| `test_games.py` | `test_the_title_in_the_default_language_else_any` |  |  | The title in the default language else any. |
| `test_games.py` | `test_without_or_with_a_broken_param_json_the_folder_names_the_game` |  |  | Without or with a broken param json the folder names the game. |
| `test_games.py` | `test_depth_doubles_and_what_is_skipped` |  |  | Depth doubles and what is skipped. |
| `test_games.py` | `test_a_games_pictures` |  |  | A games pictures. |
| `test_library.py` | `test_the_own_folder_is_made_and_a_drives_is_added` |  |  | The own folder is made and a drives is added. |
| `test_library.py` | `test_what_games_uninstall_offers` |  |  | What games uninstall offers. |
| `test_library.py` | `test_a_game_folder_itself_is_never_offered` |  |  | A game folder itself is never offered. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_games` |  |  | Installed with games. |
| `test_main_window.py` | `test_a_missing_runtime_is_said_once` |  |  | An installed KytyPS5 without the Visual C++ runtime, with where Microsoft offers it. |
| `test_main_window.py` | `test_an_older_build_is_offered_the_pinned_one` |  |  | An older build is offered the pinned one. |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The games are put in Games/PS5 in the home folder, made when the app opens, and in Games/PS5 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or remembered any more. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_a_failed_install_says_so` |  |  | A failed install says so. |
| `test_main_window.py` | `test_remove` |  |  | Remove. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | BC-250 RPCS3 Manager's design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills under the header's, a quarter of the width each, the tabs. |
| `test_main_window.py` | `test_a_newer_build_is_mentioned` |  |  | A newer build is mentioned. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_blueprint_layout` |  |  | The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also its narrowest, and what is in it asks for no more (no Play time: KytyPS5 counts none); the five tabs share the whole width, the last one up to the margin, with no line over them; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader does, and waits until KytyPS5 runs. |
| `test_main_window.py` | `test_the_controller_state_beside_the_title` |  |  | Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list of controllers, looked at again every few seconds; a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_controller_reader_asks_sdl` |  |  | The controller reader asks sdl. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_exit_kyty_is_on_while_kyty_runs_and_ends_it_at_once` |  |  | Exit KytyPS5 (owner, 22-11-2026): the first button beside KytyPS5 settings, on only while KytyPS5 runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_kyty_processes_are_found_and_ended_with_what_they_started` |  |  | The matcher finds KytyPS5's process; end() ends what it started first, then KytyPS5. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what KytyPS5 printed (emulator.log beside it, which the play mode writes with KytyPS5's own log copied in: core's gamelog). |
| `test_main_window.py` | `test_each_games_screen_setting` |  |  | The Screen setting column: full screen until another is chosen, kept in the app's settings per game, and on Start game's line at once. |
| `test_main_window.py` | `test_memory_cards_opens_the_save_folder` |  |  | Memory cards, a tab that is a button: the folder with KytyPS5's saves in Explorer, once there is one. |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_what_the_window_says_shows_no_user_name` |  |  | A path in the line under the tabs has the user's folder as Windows writes it for anyone. |
| `test_main_window.py` | `test_nothing_of_kytyps5_is_changed_while_it_runs` |  |  | Uninstall, another version and Games Uninstall wait until KytyPS5 is closed. |
| `test_play_mode.py` | `test_play_starts_kytyps5_with_the_game` |  |  | Play starts kytyps5 with the game. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_kytyps5_that_cannot_start_is_an_error` |  |  | Kytyps5 that cannot start is an error. |
| `test_play_mode.py` | `test_the_game_in_the_arguments` |  |  | The game in the arguments. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, KytyPS5's own log (kyty.log, --printf-output-file) is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_play_mode.py` | `test_the_log_names_the_game_that_starts` |  |  | The app's log has the game's title before the game starts (View logs shows it). |
| `test_shortcuts.py` | `test_the_screen_settings_options` |  |  | The screen settings options. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_game_at_the_top_of_a_drive` |  |  | The folder gets a dot there, for the closing quote in a shortcut (core's ps5_screen.folder). |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |

## apps/loader

50 tests in 4 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_games.py` | `test_the_ps4_games_of_the_user_folder_and_a_drive` |  |  | The ps4 games of the user folder and a drive. |
| `test_games.py` | `test_the_ps5_games_of_the_user_folder_and_a_drive` |  |  | The ps5 games of the user folder and a drive. |
| `test_games.py` | `test_a_ps5_game_starts_with_the_screen_setting_of_its_manager` |  |  | The settings are those of the manager's own INFO: the same file, the same key. |
| `test_games.py` | `test_the_ps3_games_of_the_user_folder_a_drive_and_rpcs3` |  |  | The ps3 games of the user folder a drive and rpcs3. |
| `test_games.py` | `test_a_ps3_game_needs_the_firmware_and_a_whole_disc` |  |  | A ps3 game needs the firmware and a whole disc. |
| `test_games.py` | `test_the_ps2_games_of_the_user_folder_and_a_drive` |  |  | The ps2 games of the user folder and a drive. |
| `test_games.py` | `test_a_ps2_game_has_the_title_of_pcsx2_and_needs_a_bios` |  |  | A ps2 game has the title of pcsx2 and needs a bios. |
| `test_games.py` | `test_the_psp_games_of_the_user_folder_a_drive_and_the_memory_stick` |  |  | The psp games of the user folder a drive and the memory stick. |
| `test_games.py` | `test_the_ps_vita_games_installed_in_vita3k` |  |  | The ps vita games installed in vita3k. |
| `test_games.py` | `test_the_ps_vita_game_that_runs_is_known_by_its_name` |  |  | The ps vita game that runs is known by its name. |
| `test_games.py` | `test_the_xbox_360_games_of_the_user_folder_and_a_drive` |  |  | The xbox 360 games of the user folder and a drive. |
| `test_games.py` | `test_it_says_what_is_missing` |  |  | It says what is missing. |
| `test_games.py` | `test_a_game_says_what_is_missing` |  |  | A game says what is missing. |
| `test_games.py` | `test_no_folder_is_made` |  |  | No folder is made. |
| `test_games.py` | `test_the_managers_are_the_apps_of_this_suite` |  |  | The names here are those of the managers' own code: a program, a folder or an emulator renamed there fails here. |
| `test_log.py` | `test_a_game_that_is_played_paused_and_stopped` |  |  | A game that is played paused and stopped. |
| `test_log.py` | `test_why_a_game_does_not_start` |  |  | Why a game does not start. |
| `test_log.py` | `test_a_service_that_did_not_stop_is_a_warning` |  |  | A service that did not stop is a warning. |
| `test_log.py` | `test_a_game_that_is_added_and_removed` |  |  | A game that is added and removed. |
| `test_log.py` | `test_the_session_says_how_a_game_ended` |  |  | The session says how a game ended. |
| `test_log.py` | `test_the_session_says_why_a_game_did_not_start` |  |  | The session says why a game did not start. |
| `test_log.py` | `test_the_two_buttons_are_in_the_log` |  |  | The two buttons are in the log. |
| `test_log.py` | `test_the_session_holds_the_recording_keys_while_the_game_runs` |  |  | Begun once the game started, looked at by watch(), let go at the end. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_first_game_is_chosen_at_once` |  |  | The first game is chosen at once. |
| `test_main_window.py` | `test_eight_squares_fill_a_row` |  |  | Eight squares fill a row. |
| `test_main_window.py` | `test_the_batteries_of_the_controllers_are_in_the_title_row` |  |  | The batteries of the controllers are in the title row. |
| `test_main_window.py` | `test_the_line_names_the_chosen_game_and_what_it_does` |  |  | The line names the chosen game and what it does. |
| `test_main_window.py` | `test_a_ps4_game_that_cannot_start_says_what_to_install` |  |  | A ps4 game that cannot start says what to install. |
| `test_main_window.py` | `test_one_click_or_key_starts_a_game_once` |  |  | One click or key starts a game once. |
| `test_main_window.py` | `test_a_click_holds_a_running_game_and_a_right_click_asks_to_stop_it` |  |  | A click holds a running game and a right click asks to stop it. |
| `test_main_window.py` | `test_a_start_minimizes_the_window_and_the_games_end_brings_it_back` |  |  | A start minimizes the window and the games end brings it back. |
| `test_main_window.py` | `test_pause_holds_the_game_and_play_lets_it_go_on` |  |  | Pause holds the game and play lets it go on. |
| `test_main_window.py` | `test_exit_ends_the_game_and_close_does_not` |  |  | Exit ends the game and close does not. |
| `test_main_window.py` | `test_nothing_is_read_behind_another_window` |  |  | Nothing is read behind another window. |
| `test_main_window.py` | `test_start_and_stop` |  |  | Start and stop. |
| `test_main_window.py` | `test_a_game_that_ends_soon_points_to_the_log` |  |  | A game that ends soon points to the log. |
| `test_main_window.py` | `test_an_added_game_is_kept_and_can_be_removed` |  |  | An added game is kept and can be removed. |
| `test_main_window.py` | `test_without_games_the_window_says_how_to_get_one` |  |  | Without games the window says how to get one. |
| `test_main_window.py` | `test_it_asks_only_while_the_menu_says_so` |  |  | It asks only while the menu says so. |
| `test_main_window.py` | `test_what_is_checked_closes_first_and_the_game_starts_after_it` |  |  | What is checked closes first and the game starts after it. |
| `test_main_window.py` | `test_a_pause_lasts_until_the_session_ends_it` |  |  | Everything and the updaters stop before the game; a game that did not start puts them back at once. |
| `test_session.py` | `test_the_game_reaches_the_session_whole` |  |  | The game reaches the session whole. |
| `test_session.py` | `test_a_game_of_an_emulator_keeps_its_file` |  |  | A game of an emulator keeps its file. |
| `test_session.py` | `test_both_buttons_for_a_second_count_once` |  |  | Both buttons for a second count once. |
| `test_session.py` | `test_holding_them_holds_the_game` |  |  | Holding them holds the game. |
| `test_session.py` | `test_the_notice_about_the_controller_runs_beside_the_game` |  |  | The session gives the notice its time at every look, with and without a controller reader. |
| `test_session.py` | `test_the_recording_keys_are_looked_at_beside_the_game` |  |  | With the process whose window is the game's: the program that was started, then what a launcher left. |
| `test_session.py` | `test_a_launcher_that_left_is_not_the_games_end` |  |  | A launcher that left is not the games end. |

## apps/logwatch

145 tests in 12 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_setting` |  |  | A setting. |
| `test_app_log.py` | `test_turning_the_service_off` |  |  | Turning the service off. |
| `test_app_log.py` | `test_an_ignored_line_without_its_text` |  |  | An ignored line without its text. |
| `test_app_log.py` | `test_what_a_chosen_row_says_is_not_logged` |  |  | What a chosen row says is not logged. |
| `test_coverage.py` | `test_what_the_service_reads` |  |  | What the service reads. |
| `test_coverage.py` | `test_a_new_log_has_no_decision` |  |  | The rules are narrow enough for that: a log of the driver, of Windows or of an app of ours shows when it is new. |
| `test_coverage.py` | `test_every_decision_says_why` |  |  | Every decision says why. |
| `test_coverage.py` | `test_the_reader_and_the_decision_name_the_same_files` |  |  | A file the decisions call read is one the service has a reader for. |
| `test_coverage.py` | `test_the_settings_in_a_file` |  |  | The settings in a file. |
| `test_coverage.py` | `test_a_place_has_no_user_and_no_number_of_one_run` |  |  | A place has no user and no number of one run. |
| `test_coverage.py` | `test_the_files_that_changed_and_no_others` |  |  | The files that changed and no others. |
| `test_coverage.py` | `test_a_new_log_is_told_once` |  |  | A new log is told once. |
| `test_coverage.py` | `test_a_flood_of_new_logs_is_counted` |  |  | A flood of new logs is counted. |
| `test_coverage.py` | `test_it_runs_after_an_install_and_once_a_week` |  |  | It runs after an install and once a week. |
| `test_coverage.py` | `test_a_check_that_fails_says_so_and_is_not_tried_each_minute` |  |  | A check that fails says so and is not tried each minute. |
| `test_coverage.py` | `test_a_series_ends_a_check_that_runs` |  |  | A series ends a check that runs. |
| `test_coverage.py` | `test_every_event_log_of_this_windows_has_a_decision` |  |  | Every event log of this windows has a decision. |
| `test_coverage.py` | `test_the_first_decision_that_fits_counts` |  |  | The first decision that fits counts. |
| `test_failed.py` | `test_a_recording_that_hangs_ends_the_service` |  |  | A recording that hangs ends the service. |
| `test_failed.py` | `test_a_good_look_counts_and_a_failed_one_does_not` |  |  | A good look counts and a failed one does not. |
| `test_failed.py` | `test_turning_it_off_is_no_failure` |  |  | Turning it off is no failure. |
| `test_failed.py` | `test_the_task_runs_the_users_app_with_the_users_rights` |  |  | The task runs the users app with the users rights. |
| `test_failed.py` | `test_what_is_said` |  |  | What is said. |
| `test_failed.py` | `test_a_game_comes_first` |  |  | A game comes first. |
| `test_failed.py` | `test_the_same_message_once_an_hour` |  |  | The same message once an hour. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_nothing_shows_until_a_search` |  |  | Nothing shows until a search. |
| `test_main_window.py` | `test_the_filters_work_on_the_search_that_was_done` |  |  | The filters work on the search that was done. |
| `test_main_window.py` | `test_a_line_that_came_more_than_once_stands_there_once` |  |  | A line that came more than once stands there once. |
| `test_main_window.py` | `test_a_line_is_ignored_and_recorded_again` |  |  | A line is ignored and recorded again. |
| `test_main_window.py` | `test_a_full_list_says_so` |  |  | A full list says so. |
| `test_main_window.py` | `test_a_period_of_the_users_own` |  |  | A period of the users own. |
| `test_main_window.py` | `test_a_controllers_a_opens_the_keyboard_and_enter_searches` |  |  | A controllers a opens the keyboard and enter searches. |
| `test_main_window.py` | `test_a_finding_opens_the_lines_around_it` |  |  | A finding opens the lines around it. |
| `test_main_window.py` | `test_the_service_page_and_turning_it_on_and_off` |  |  | The service page and turning it on and off. |
| `test_main_window.py` | `test_the_window_closes_once_the_service_is_on` |  |  | The window closes once the service is on. |
| `test_main_window.py` | `test_the_settings_reach_the_service` |  |  | The settings reach the service. |
| `test_main_window.py` | `test_the_seven_switches` |  |  | The seven switches. |
| `test_main_window.py` | `test_purge_goes_through_the_service_when_it_runs` |  |  | Purge goes through the service when it runs. |
| `test_main_window.py` | `test_the_dashboard` |  |  | The dashboard. |
| `test_main_window.py` | `test_the_dashboard_fills_the_screen_or_is_a_bar` |  |  | The dashboard fills the screen or is a bar. |
| `test_main_window.py` | `test_a_message_comes_once` |  |  | A message comes once. |
| `test_main_window.py` | `test_only_a_known_action_and_a_real_user_reach_windows` |  |  | Only a known action and a real user reach windows. |
| `test_main_window.py` | `test_a_checkout_never_becomes_a_service` |  |  | A checkout never becomes a service. |
| `test_main_window.py` | `test_the_recorder_page_has_its_clock` |  |  | The recorder page has its clock. |
| `test_minutes.py` | `test_a_moment_is_found_in_the_file` |  |  | A moment is found in the file. |
| `test_minutes.py` | `test_minutes_go_over_midnight_and_a_day_without_a_file_is_no_fault` |  |  | Minutes go over midnight and a day without a file is no fault. |
| `test_minutes.py` | `test_the_last_the_lowest_and_the_highest` |  |  | The last the lowest and the highest. |
| `test_minutes.py` | `test_lines_from_before_the_new_columns_are_read` |  |  | Lines from before the new columns are read. |
| `test_minutes.py` | `test_a_line_that_was_cut_off_by_the_stop_is_no_fault` |  |  | A line that was cut off by the stop is no fault. |
| `test_minutes.py` | `test_before_a_fault_what_came_after_the_new_start_is_left_out` |  |  | Before a fault what came after the new start is left out. |
| `test_minutes.py` | `test_one_stop_is_one_fault` |  |  | One stop is one fault. |
| `test_minutes.py` | `test_every_value_of_the_page_is_a_column_of_the_file` |  |  | Every value of the page is a column of the file. |
| `test_minutes.py` | `test_the_page_shows_the_last_minutes_masked` |  |  | The page shows the last minutes masked. |
| `test_minutes.py` | `test_a_time_is_chosen_from_lists` |  |  | A time is chosen from lists. |
| `test_minutes.py` | `test_the_menu_has_the_faults` |  |  | The menu has the faults. |
| `test_minutes.py` | `test_nothing_recorded_yet` |  |  | Nothing recorded yet. |
| `test_on_top.py` | `test_which_program_is_ours` |  |  | Which program is ours. |
| `test_on_top.py` | `test_a_game_waits_and_the_portal_does_not` |  |  | A game waits and the portal does not. |
| `test_on_top.py` | `test_it_takes_no_focus_and_fits` |  |  | It takes no focus and fits. |
| `test_programs.py` | `test_3dmark_says_why_a_test_failed` |  |  | 3dmark says why a test failed. |
| `test_programs.py` | `test_a_game_that_fails_shows_its_last_lines_once` |  |  | A game that fails shows its last lines once. |
| `test_programs.py` | `test_an_installer_that_fails` |  |  | An installer that fails. |
| `test_programs.py` | `test_the_drivers_windows_installs` |  |  | The drivers windows installs. |
| `test_programs.py` | `test_the_gpu_drivers_installer` |  |  | The gpu drivers installer. |
| `test_programs.py` | `test_what_stays_wrong_is_told_once` |  |  | What stays wrong is told once. |
| `test_recorder.py` | `test_each_source_has_its_turn` |  |  | Each source has its turn. |
| `test_recorder.py` | `test_the_first_lines_say_what_changed_and_what_was_cut_off` |  |  | The first lines say what changed and what was cut off. |
| `test_recorder.py` | `test_without_full_only_what_went_wrong_is_kept` |  |  | Without full only what went wrong is kept. |
| `test_recorder.py` | `test_a_changed_setting_works_at_once` |  |  | A changed setting works at once. |
| `test_recorder.py` | `test_a_source_that_fails_says_so_once_and_the_others_go_on` |  |  | A source that fails says so once and the others go on. |
| `test_recorder.py` | `test_a_benchmark_series_gets_the_lightest_state` |  |  | A benchmark series gets the lightest state. |
| `test_recorder.py` | `test_during_a_driver_test_only_the_log_check_waits` |  |  | During a driver test only the log check waits. |
| `test_recorder.py` | `test_a_message_only_for_news` |  |  | A message only for news. |
| `test_recorder.py` | `test_an_ignored_line_is_not_recorded_and_counted` |  |  | An ignored line is not recorded and counted. |
| `test_recorder.py` | `test_what_the_disk_does_not_take_waits` |  |  | What the disk does not take waits. |
| `test_recorder.py` | `test_an_index_that_fails_is_made_later` |  |  | An index that fails is made later. |
| `test_recorder.py` | `test_a_list_that_is_not_ours_ignores_nothing` |  |  | A list that is not ours ignores nothing. |
| `test_recorder.py` | `test_purge_and_what_is_too_old` |  |  | Purge and what is too old. |
| `test_recorder.py` | `test_a_broken_state_is_no_reason_to_stop` |  |  | A broken state is no reason to stop. |
| `test_recorder.py` | `test_the_options_take_only_what_they_know` |  |  | The options take only what they know. |
| `test_recorder.py` | `test_the_service_needs_no_qt` |  |  | The service runs all the time: Qt would cost memory for nothing. |
| `test_sources.py` | `test_an_apps_lines_get_the_tags_and_its_own_name` |  |  | An apps lines get the tags and its own name. |
| `test_sources.py` | `test_the_form_with_the_tags_and_the_older_one_in_one_file` |  |  | The form with the tags and the older one in one file. |
| `test_sources.py` | `test_an_emulators_line_with_tags_shows_its_text` |  |  | An emulators line with tags shows its text. |
| `test_sources.py` | `test_a_log_that_turned_over_loses_nothing` |  |  | A log that turned over loses nothing. |
| `test_sources.py` | `test_an_emulators_output_is_a_games_and_never_floods` |  |  | An emulators output is a games and never floods. |
| `test_sources.py` | `test_a_link_out_of_the_folder_is_not_followed` |  |  | A link out of the folder is not followed. |
| `test_sources.py` | `test_the_steps_of_a_benchmark_series` |  |  | The steps of a benchmark series. |
| `test_sources.py` | `test_the_drivers_log_of_a_program_that_draws` |  |  | The drivers log of a program that draws. |
| `test_sources.py` | `test_a_program_that_draws_never_floods` |  |  | A program that draws never floods. |
| `test_sources.py` | `test_the_drivers_lines_come_once_and_with_their_time` |  |  | The drivers lines come once and with their time. |
| `test_sources.py` | `test_a_driver_loaded_again_is_read_from_its_first_line` |  |  | Issue 313: the driver counts from 0 again, for example after its install, while Windows stays up. |
| `test_sources.py` | `test_a_machine_without_the_driver_gives_nothing` |  |  | A machine without the driver gives nothing. |
| `test_sources.py` | `test_a_line_of_a_healthy_board_is_no_fault` |  |  | A line of a healthy board is no fault. |
| `test_sources.py` | `test_a_line_about_a_timeout_is_one` |  |  | A line about a timeout is one. |
| `test_sources.py` | `test_a_crash_of_a_program_names_the_file` |  |  | A crash of a program names the file. |
| `test_sources.py` | `test_the_events_with_a_finding` |  |  | The events with a finding. |
| `test_sources.py` | `test_what_is_no_event_is_left_out` |  |  | What is no event is left out. |
| `test_sources.py` | `test_the_question_for_windows_is_whole` |  |  | The question for windows is whole. |
| `test_sources.py` | `test_the_same_event_does_not_come_twice_after_a_restart` |  |  | The same event does not come twice after a restart. |
| `test_sources.py` | `test_an_old_crash_report_counts_once_and_has_its_own_time` |  |  | An old crash report counts once and has its own time. |
| `test_sources.py` | `test_the_start_log_and_a_start_that_stopped` |  |  | The start log and a start that stopped. |
| `test_sources.py` | `test_a_restart_that_hung_is_found_once` |  |  | A restart that hung is found once. |
| `test_sources.py` | `test_windows_ending_for_a_restart` |  |  | Windows ending for a restart. |
| `test_sources.py` | `test_a_connection_is_a_line_when_it_opens_and_when_it_is_gone` |  |  | A connection is a line when it opens and when it is gone. |
| `test_sources.py` | `test_a_line_of_the_counters_has_every_column` |  |  | A line of the counters has every column. |
| `test_sources.py` | `test_what_the_recorder_page_needs_more_is_at_the_end_of_the_line` |  |  | What the recorder page needs more is at the end of the line. |
| `test_sources.py` | `test_what_went_wrong_is_a_finding` |  |  | Whatever the language of Windows: only its numbers and names are read. |
| `test_sources.py` | `test_of_powershell_only_the_errors_are_asked_for` |  |  | Of powershell only the errors are asked for. |
| `test_sources.py` | `test_a_service_that_says_nothing_has_no_finding` |  |  | A service that says nothing has no finding. |
| `test_sources.py` | `test_an_error_of_powershell_without_its_command` |  |  | The labels are in the language of Windows, and the program's own line has the whole command, with a key in it. |
| `test_sources.py` | `test_a_network_that_was_gone_is_told_when_it_is_back` |  |  | A network that was gone is told when it is back. |
| `test_sources.py` | `test_a_network_that_stays_away_is_told_once` |  |  | A network that stays away is told once. |
| `test_sources.py` | `test_the_network_goes_at_every_shutdown_and_start` |  |  | The network goes at every shutdown and start. |
| `test_sources.py` | `test_a_shutdown_that_is_read_first_hides_no_earlier_loss` |  |  | The service reads each log by itself, so after a time without it the shutdown of the evening can come first. |
| `test_sources.py` | `test_a_bluetooth_device_that_goes_with_a_shutdown_is_no_fault` |  |  | A bluetooth device that goes with a shutdown is no fault. |
| `test_store.py` | `test_a_line_comes_back_as_it_went` |  |  | A line comes back as it went. |
| `test_store.py` | `test_a_search_finds_a_part_of_a_word_the_newest_first` |  |  | A search finds a part of a word the newest first. |
| `test_store.py` | `test_short_words_signs_and_quotes_are_looked_for_too` |  |  | Short words signs and quotes are looked for too. |
| `test_store.py` | `test_the_filters` |  |  | The filters. |
| `test_store.py` | `test_the_totals_the_findings_and_the_last_lines` |  |  | The totals the findings and the last lines. |
| `test_store.py` | `test_the_same_line_counts_over_the_days` |  |  | The same line counts over the days. |
| `test_store.py` | `test_a_line_that_was_cut_off_does_not_spoil_the_next` |  |  | A line that was cut off does not spoil the next. |
| `test_store.py` | `test_a_write_that_fails_leaves_nothing` |  |  | A write that fails leaves nothing. |
| `test_store.py` | `test_the_index_catches_up_and_a_broken_one_is_made_again` |  |  | The index catches up and a broken one is made again. |
| `test_store.py` | `test_a_reader_changes_nothing` |  |  | A reader changes nothing. |
| `test_store.py` | `test_old_days_go_and_today_stays` |  |  | Old days go and today stays. |
| `test_wiki_table.py` | `test_every_finding_is_on_the_page_or_waits_for_proof` |  |  | Every finding is on the page or waits for proof. |
| `test_wiki_table.py` | `test_every_reason_to_leave_a_log_out_is_on_the_page` |  |  | Every reason to leave a log out is on the page. |
| `test_windows.py` | `test_who_takes_the_front` |  |  | Who takes the front. |
| `test_windows.py` | `test_a_message_and_its_words` |  |  | A message and its words. |
| `test_windows.py` | `test_a_program_that_does_not_answer_is_told_once_with_how_long` |  |  | A program that does not answer is told once with how long. |
| `test_windows.py` | `test_the_end_of_a_program` |  |  | The end of a program. |
| `test_windows.py` | `test_a_device_tells_itself_once` |  |  | A device tells itself once. |
| `test_windows.py` | `test_the_screen_and_the_sound` |  |  | The screen and the sound. |
| `test_windows.py` | `test_what_a_description_says` |  |  | What a description says. |
| `test_windows.py` | `test_another_description_of_the_same_screen` |  |  | Another description of the same screen. |
| `test_windows.py` | `test_the_description_is_remembered` |  |  | The description is remembered. |
| `test_windows.py` | `test_two_windows_that_fight_for_the_front` |  |  | Two windows that fight for the front. |
| `test_windows.py` | `test_the_service_reads_the_file` |  |  | The service reads the file. |
| `test_windows.py` | `test_the_file_turns_over` |  |  | The file turns over. |
| `test_windows.py` | `test_the_helper_starts_without_qt` |  |  | The helper starts without qt. |
| `test_windows.py` | `test_the_board_answers` |  |  | The board answers. |

## apps/overlay

21 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_settings_and_not_the_values` |  |  | The settings and not the values. |
| `test_overlay.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_overlay.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_overlay.py` | `test_format_reading` |  |  | Format reading. |
| `test_overlay.py` | `test_format_missing_values` |  |  | Format missing values. |
| `test_overlay.py` | `test_vram_without_its_size` |  |  | Vram without its size. |
| `test_overlay.py` | `test_screen_without_a_refresh_rate` |  |  | Screen without a refresh rate. |
| `test_overlay.py` | `test_warm_is_amber_and_hot_is_orange` |  |  | Two steps that differ (owner, 22-12-2026): the accent from 80 °C, orange from 90 °C. |
| `test_overlay.py` | `test_window_shows_the_machine` |  |  | Window shows the machine. |
| `test_overlay.py` | `test_without_amds_driver_the_rows_say_why` |  |  | Without amds driver the rows say why. |
| `test_overlay.py` | `test_the_boards_driver_fills_the_rows_of_amds_driver` |  |  | The boards driver fills the rows of amds driver. |
| `test_overlay.py` | `test_window_flags` |  |  | Window flags. |
| `test_overlay.py` | `test_rows_can_be_hidden` |  |  | Rows can be hidden. |
| `test_overlay.py` | `test_the_text_is_read_from_the_couch` |  |  | Owner, 22-12-2026: 20 px in silver, a hot value in its own color. |
| `test_overlay.py` | `test_the_style_is_set_only_when_the_color_changes` |  |  | The style is set only when the color changes. |
| `test_overlay.py` | `test_it_opens_inside_the_screen` |  |  | A place saved at the right edge by a smaller window. |
| `test_overlay.py` | `test_the_menu_opens_its_rows_twice` |  |  | A menu behind an entry stays while its own menu is open. |
| `test_overlay.py` | `test_the_last_row_stays` |  |  | The last row stays. |
| `test_overlay.py` | `test_menu_choices_are_remembered` |  |  | Menu choices are remembered. |
| `test_overlay.py` | `test_position_is_remembered` |  |  | Position is remembered. |
| `test_overlay.py` | `test_closing_the_window_ends_the_app` |  |  | A Qt.Tool window does not count for quitOnLastWindowClosed: Quit, Escape and Windows' close end the app themselves, or it runs on without a window. |

## apps/password

24 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_buttons_and_never_the_password` |  |  | The buttons and never the password. |
| `test_generator.py` | `test_the_rules_are_eight_or_fifteen_characters_of_printable_ascii_without_the_space` |  |  | The rules are eight or fifteen characters of printable ascii without the space. |
| `test_generator.py` | `test_every_password_has_a_capital_a_small_letter_a_number_and_a_special_character` |  |  | Every password has a capital a small letter a number and a special character. |
| `test_generator.py` | `test_meets_rules_refuses_what_lacks_a_kind_a_length_or_a_character` |  |  | Meets rules refuses what lacks a kind a length or a character. |
| `test_generator.py` | `test_a_password_has_no_other_length` |  |  | A password has no other length. |
| `test_generator.py` | `test_the_characters_come_from_secrets` |  |  | The characters come from secrets. |
| `test_generator.py` | `test_every_kind_turns_up_in_every_position` |  |  | Every kind turns up in every position. |
| `test_generator.py` | `test_a_generator_never_gives_the_same_password_twice` |  |  | A generator never gives the same password twice. |
| `test_generator.py` | `test_a_generator_remembers_digests_not_passwords` |  |  | A generator remembers digests not passwords. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_window_opens_with_a_password_and_its_buttons` |  |  | Window opens with a password and its buttons. |
| `test_main_window.py` | `test_the_password_is_in_a_fixed_width_font` |  |  | The password is in a fixed width font. |
| `test_main_window.py` | `test_the_password_is_shown_as_plain_text` |  |  | A password with angle brackets is shown as it is, not read as markup. |
| `test_main_window.py` | `test_each_length_makes_a_new_password_of_its_length` |  |  | Each length makes a new password of its length. |
| `test_main_window.py` | `test_the_info_symbol_names_the_standards_with_both_lengths` |  |  | The info symbol names the standards with both lengths. |
| `test_main_window.py` | `test_a_long_password_fits_the_window` |  |  | A long password fits the window. |
| `test_main_window.py` | `test_copy_puts_the_password_on_the_clipboard_as_a_secret` |  |  | Copy puts the password on the clipboard as a secret. |
| `test_main_window.py` | `test_the_clipboard_is_cleared_when_the_time_is_over` |  |  | The clipboard is cleared when the time is over. |
| `test_main_window.py` | `test_a_new_password_takes_the_old_one_off_the_clipboard` |  |  | A new password takes the old one off the clipboard. |
| `test_main_window.py` | `test_what_you_copied_elsewhere_stays_on_the_clipboard` |  |  | What you copied elsewhere stays on the clipboard. |
| `test_main_window.py` | `test_closing_ends_the_password` |  |  | Closing ends the password. |
| `test_main_window.py` | `test_nothing_is_written` |  |  | The folder the settings would go to stays empty. |
| `test_main_window.py` | `test_the_package_opens_no_file_and_keeps_no_setting` |  |  | The package opens no file and keeps no setting. |

## apps/pcsx2

144 tests in 15 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_catalogue.py` | `test_titles_from_the_game_index` |  |  | Titles from the game index. |
| `test_catalogue.py` | `test_the_titles_are_read_again_when_the_file_changes` |  |  | The titles are read again when the file changes. |
| `test_catalogue.py` | `test_widescreen_patches_are_looked_up_as_pcsx2_does` |  |  | Widescreen patches are looked up as pcsx2 does. |
| `test_catalogue.py` | `test_a_build_keeps_its_catalog_in_its_resources_folder` |  |  | The Windows build brings both files in resources beside pcsx2-qt.exe (the pinned 7z, read on 07-12-2026). |
| `test_controllers.py` | `test_the_controllers_sdl_lists` |  |  | The controllers sdl lists. |
| `test_controllers.py` | `test_no_reader_is_no_answer` |  |  | No reader is no answer. |
| `test_emulator.py` | `test_the_pin_points_at_the_release` |  |  | The addresses follow the pinned version, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_pcsx2_updated_itself` |  |  | PCSX2's updater writes another build over the program it runs from, in the same folder. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_pcsx2s_command_names_the_build_in_use_and_the_shared_data_folder` |  |  | PCSX2 on Windows keeps its data in Documents, or beside its program in portable mode: -datapath gives every build one folder, PCSX2 in the app's own. |
| `test_emulator.py` | `test_the_runtime_pcsx2_needs` |  |  | The runtime pcsx2 needs. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_a_newer_pcsx2_build` |  |  | Any build newer than the pinned nightly, a nightly or a stable (owner, 28-11-2026: the nightly builds). |
| `test_emulator.py` | `test_the_builds_on_github` |  |  | The version manager's list: the Windows archive of the nightlies on the first page and of the newest stable, which they push off it. |
| `test_emulator.py` | `test_a_nightly_beside_the_pinned_one` |  |  | A build from the version manager brings its own catalog, beside it; the one in use stays in use. |
| `test_games.py` | `test_system_cnf_is_read` |  |  | System cnf is read. |
| `test_games.py` | `test_the_serial_as_pcsx2_shows_it` |  |  | The serial as pcsx2 shows it. |
| `test_games.py` | `test_an_iso_is_read` |  |  | An iso is read. |
| `test_games.py` | `test_files_that_are_no_ps2_games` |  |  | Files that are no ps2 games. |
| `test_games.py` | `test_compressed_images_are_listed_under_their_name` |  |  | Compressed images are listed under their name. |
| `test_games.py` | `test_scan_finds_games_sorted_once_and_not_too_deep` |  |  | Scan finds games sorted once and not too deep. |
| `test_games.py` | `test_the_crc_as_pcsx2_computes_it` |  |  | Every 32-bit word XORed; the bytes after the last whole word left out. |
| `test_games.py` | `test_the_title_from_pcsx2s_catalogue_or_the_file` |  |  | The title from pcsx2s catalogue or the file. |
| `test_games.py` | `test_a_serial_is_cut_out_of_a_files_name` |  |  | A serial is cut out of a files name. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_library.py` | `test_fixed_folders_are_made_and_found` |  |  | Fixed folders are made and found. |
| `test_library.py` | `test_removal_items_are_the_image_and_the_shortcut` |  |  | Removal items are the image and the shortcut. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_bios_and_games` |  |  | Installed with bios and games. |
| `test_main_window.py` | `test_the_controller_state` |  |  | In the title row: whether a controller is connected, from SDL's list, looked at again every few seconds (owner, 24-10-2026: a controller switched off by its idle timer left a game without one); a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_play_time_in_the_header` |  |  | The time spent in all games together, as PCSX2 counts it in playtime.dat, with each game in the tip; a dash while there is none. |
| `test_main_window.py` | `test_pcsx2_updated_itself` |  |  | PCSX2's updater wrote another build over the program the app installed, whose size build.json holds. |
| `test_main_window.py` | `test_the_bios_is_taken_from_the_apps_folder` |  |  | The dump put in Games/PS2/BIOS is copied into PCSX2's bios folder with the files beside it, once PCSX2 is installed and while it does not run (owner, 03-11-2026), and PCSX2 uses it; an unchanged folder copies nothing again. |
| `test_main_window.py` | `test_pcsx2_is_set_up_once_installed` |  |  | Before PCSX2 is installed nothing is written; then its settings get what the app owns, and a game starts straight away. |
| `test_main_window.py` | `test_pcsx2s_titles_name_the_games` |  |  | With PCSX2's catalog in the build in use, a game is named as PCSX2 names it, in the table; a game PCSX2 does not know keeps its file's name, without the serial in it. |
| `test_main_window.py` | `test_each_games_screen` |  |  | The Screen column: Widescreen only for a game PCSX2 has a widescreen patch for, the choice kept in the game's own settings in PCSX2; a compressed image has no choice; nothing is written while PCSX2 runs. |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The games are put in Games/PS2 in the home folder, made with its BIOS folder when the app opens, and in Games/PS2 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or remembered any more. |
| `test_main_window.py` | `test_a_compressed_image_is_marked` |  |  | A compressed image is marked. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_install_needs_a_tar_that_reads_7z_and_pcsx2_its_runtime` |  |  | Windows 10's tar cannot unpack PCSX2's archive: Install says so and asks nothing. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | The look in the suites accent. |
| `test_main_window.py` | `test_a_newer_pcsx2_is_mentioned` |  |  | A newer pcsx2 is mentioned. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_blueprint_layout` |  |  | The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also its narrowest, and what is in it asks for no more; Play time the last pill of the second row but Clean up; the five tabs share the whole width, the last one up to the margin, with no line over them; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_pcsx2s_window` |  |  | PCSX2 settings, left of Games Uninstall (Remove game… until 20-11-2026; owner, 18-11-2026, as BC-250 PPSSPP Manager's): PCSX2's own window, the build in use with the app's data folder and without a game; off until PCSX2 is installed. |
| `test_main_window.py` | `test_pcsx2s_last_run_is_logged_once` |  |  | PCSX2's own log of its last run (the game, the play time, the controller) goes into the app's log the next time the window looks, once per run; a run without a game is nothing to say. |
| `test_main_window.py` | `test_the_tabs_follow_pcsx2s_folder` |  |  | The Memory cards tab reads PCSX2's folder when the window refreshes, and nothing of its is written while PCSX2 runs. |
| `test_main_window.py` | `test_the_state_lines_links_take_a_click` |  |  | The PCSX2 and BIOS lines hold links (the release notes, PCSX2's BIOS page): a state line takes a click on a link, not only a selection of its text (owner, 24-10-2026: found in BC-250 shadPS4 Manager's window, built the same way, where a click on a link did nothing). |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader does, and waits until PCSX2 runs. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_exit_pcsx2_is_on_while_pcsx2_runs_and_ends_it_at_once` |  |  | Exit PCSX2 (owner, 22-11-2026): the first button beside PCSX2 settings, on only while PCSX2 runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_pcsx2_processes_are_found_and_ended_with_what_they_started` |  |  | The matcher finds PCSX2's process; end() ends what it started first, then PCSX2. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what PCSX2 printed (emulator.log beside it, which the play mode writes with PCSX2's own log copied in: core's gamelog). |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_no_user_name_in_an_error_or_a_path` |  |  | A path the window shows has the user's folder as Windows writes it for anyone, never with the user's name. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running PCSX2 left some and said it was removed. |
| `test_memcard_icon.py` | `test_rez_as_mymcs_opengl_viewer_draws_it` |  |  | Rez as mymcs opengl viewer draws it. |
| `test_memcard_icon.py` | `test_vertex_colours_and_light` |  |  | Vertex colours and light. |
| `test_memcard_icon.py` | `test_back_faces_are_left_out` |  |  | Back faces are left out. |
| `test_memcard_icon.py` | `test_the_texture_and_its_mipmaps` |  |  | The texture and its mipmaps. |
| `test_memcard_page.py` | `test_the_cards_and_the_saves` |  |  | The cards and the saves. |
| `test_memcard_page.py` | `test_the_slot_is_chosen_in_the_tab` |  |  | A card into a slot, which takes it from the card there; out of its slot; written in PCSX2's settings and shown in the list; not while PCSX2 runs. |
| `test_memcard_page.py` | `test_import_export_copy_delete` |  |  | Import export copy delete. |
| `test_memcard_page.py` | `test_new_card_format_and_check` |  |  | New card format and check. |
| `test_memcard_page.py` | `test_an_unexpected_error_frees_the_page` |  |  | A job that raises what it does not catch: the page says so and is free again; the app's log has it. |
| `test_memcard_page.py` | `test_a_failed_icon_is_the_running_saves` |  |  | An icon job that raised: its own save gets no icon, and a save chosen meanwhile is still drawn. |
| `test_memcard_page.py` | `test_new_card_dialog` |  |  | New card dialog. |
| `test_memcard_page.py` | `test_nothing_written_while_pcsx2_runs` |  |  | Nothing written while pcsx2 runs. |
| `test_memcard_page.py` | `test_no_cards_yet` |  |  | No cards yet. |
| `test_memcard_page.py` | `test_titles_as_shown` |  |  | Titles as shown. |
| `test_memcard_page.py` | `test_a_delete_asks_first` |  |  | A delete asks first. |
| `test_memcards.py` | `test_the_card_folder_and_the_slots` |  |  | The card folder and the slots. |
| `test_memcards.py` | `test_the_cards_pcsx2_lists` |  |  | The cards pcsx2 lists. |
| `test_memcards.py` | `test_the_saves_on_a_card` |  |  | The saves on a card. |
| `test_memcards.py` | `test_import_gives_mymcs_card` |  |  | Import gives mymcs card. |
| `test_memcards.py` | `test_a_ps1_save_is_listed_with_its_title` |  |  | A ps1 save is listed with its title. |
| `test_memcards.py` | `test_delete_gives_mymcs_card` |  |  | Delete gives mymcs card. |
| `test_memcards.py` | `test_a_new_card_is_mymcs_format` |  |  | A new card is mymcs format. |
| `test_memcards.py` | `test_export_gives_mymcs_file` |  |  | Export gives mymcs file. |
| `test_memcards.py` | `test_a_save_already_on_the_card_is_left_alone` |  |  | A save already on the card is left alone. |
| `test_memcards.py` | `test_copy_between_cards` |  |  | Copy between cards. |
| `test_memcards.py` | `test_a_card_too_full_gets_nothing` |  |  | A card too full gets nothing. |
| `test_memcards.py` | `test_the_space_is_counted_as_the_card_uses_it` |  |  | A save's folder and files in whole clusters, and the card's root folder growing a cluster for every two saves (a deleted save's slot used again first): exactly what the card then has less. |
| `test_memcards.py` | `test_format_keeps_the_size_and_kind` |  |  | Format keeps the size and kind. |
| `test_memcards.py` | `test_new_cards_of_every_size` |  |  | New cards of every size. |
| `test_memcards.py` | `test_new_card_names` |  |  | New card names. |
| `test_memcards.py` | `test_check_finds_a_damaged_page` |  |  | Check finds a damaged page. |
| `test_memcards.py` | `test_backups_are_named_by_date_and_the_newest_kept` |  |  | Backups are named by date and the newest kept. |
| `test_memcards.py` | `test_pcsx2_running` |  |  | PCSX2 by its program's name, as Windows lists it, in any case; ended with what it started. |
| `test_memcards.py` | `test_nothing_is_written_while_pcsx2_runs` |  |  | Nothing is written while pcsx2 runs. |
| `test_memcards.py` | `test_files_that_are_not_saves` |  |  | Files that are not saves. |
| `test_memcards.py` | `test_a_name_with_a_byte_over_127` |  |  | mymc++ issue #11: such a name stopped the card being read. |
| `test_memcards.py` | `test_a_save_with_a_folder_in_it_is_deleted` |  |  | _remove_dir added str and bytes for a folder inside a save. |
| `test_memcards.py` | `test_a_failed_import_takes_out_what_it_wrote` |  |  | The card code's own cleanup (without memcards.py counting the space first): the error is the card's, and no half save stays. |
| `test_memcards.py` | `test_an_icon_frame_without_keys` |  |  | mymc++ issue #26: such a frame was read as 16 bytes, and the texture after it was lost. |
| `test_memcards.py` | `test_lzari_never_loads_a_module_from_the_path` |  |  | Lzari never loads a module from the path. |
| `test_memcards.py` | `test_a_max_export_of_a_title_without_ascii` |  |  | A title the substitution tables do not cover: ? |
| `test_memcards.py` | `test_the_ecc_code_prints_nothing` |  |  | The ecc code prints nothing. |
| `test_memcards.py` | `test_card_sizes_no_card_has` |  |  | Card sizes no card has. |
| `test_pcsx2_settings.py` | `test_a_first_start_gets_pcsx2s_own_defaults` |  |  | No PCSX2.ini yet: PCSX2 2.8.2's defaults (its hotkeys too, which only its reset writes) with what the app owns; a second run changes nothing. |
| `test_pcsx2_settings.py` | `test_the_defaults_hold_nothing_personal` |  |  | The defaults hold nothing personal. |
| `test_pcsx2_settings.py` | `test_an_existing_file_keeps_everything_else` |  |  | An existing file keeps everything else. |
| `test_pcsx2_settings.py` | `test_a_controller_mapped_in_pcsx2_stays` |  |  | A controller mapped in pcsx2 stays. |
| `test_pcsx2_settings.py` | `test_the_bios_is_left_when_it_is_there` |  |  | The bios is left when it is there. |
| `test_pcsx2_settings.py` | `test_no_bios_no_bios_key` |  |  | No bios no bios key. |
| `test_pcsx2_settings.py` | `test_the_ini_is_changed_line_by_line` |  |  | The ini is changed line by line. |
| `test_pcsx2_settings.py` | `test_each_games_screen` |  |  | Each games screen. |
| `test_pcsx2_settings.py` | `test_game_settings_follow_pcsx2s_folder` |  |  | Game settings follow pcsx2s folder. |
| `test_pcsx2_settings.py` | `test_quit_with_select_and_start_is_set_only_without_a_line` |  |  | The quit chord is a default (owner, 29-11-2026: the Settings tab's switch went): prepare() sets it while PCSX2.ini has no ShutdownVM line, and a line PCSX2 holds, empty or another key, stays. |
| `test_pcsx2_settings.py` | `test_player_2_is_left_as_the_file_holds_it` |  |  | Player 2 is PCSX2's own controller settings' (owner, 29-11-2026): prepare() writes nothing under [Pad2]. |
| `test_pcsx2_settings.py` | `test_the_memory_card_slots` |  |  | The memory card slots. |
| `test_play_mode.py` | `test_play_starts_pcsx2_with_the_game` |  |  | Play starts pcsx2 with the game. |
| `test_play_mode.py` | `test_the_game_started_goes_to_the_apps_log` |  |  | By its file's name alone, as the Bazzite suite's run wrapper writes it. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_pcsx2_that_cannot_start_is_an_error` |  |  | Pcsx2 that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, PCSX2's own log (emulog.txt in its data folder) is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_record.py` | `test_the_disc_is_read_from_pcsx2s_arguments` |  |  | The disc is read from pcsx2s arguments. |
| `test_record.py` | `test_the_title_is_pcsx2s_else_from_the_files_name` |  |  | The title is pcsx2s else from the files name. |
| `test_record.py` | `test_the_log_and_the_keys_of_a_run` |  |  | The log and the keys of a run. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_userdata.py` | `test_pcsx2s_own_folder` |  |  | The PCSX2 folder PCSX2 makes in the one -datapath names: the app's own, which every build shares. |
| `test_userdata.py` | `test_the_bios_dumps` |  |  | The bios dumps. |
| `test_userdata.py` | `test_a_dump_is_removed_with_its_files` |  |  | A dump is removed with its files. |
| `test_userdata.py` | `test_pcsx2s_last_run` |  |  | The log's version, game, controllers (each once) and the play time PCSX2 counted; without that line (PCSX2 did not shut down by itself) the last time stamp; without a log nothing. |
| `test_userdata.py` | `test_pcsx2s_play_times` |  |  | Pcsx2s play times. |
| `test_userdata.py` | `test_a_play_time_in_words` |  |  | A play time in words. |

## apps/ppsspp

101 tests in 13 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_controllers.py` | `test_the_controllers_sdl_lists` |  |  | The controllers sdl lists. |
| `test_controllers.py` | `test_no_reader_is_no_answer` |  |  | No reader is no answer. |
| `test_emulator.py` | `test_the_pin_points_at_the_release` |  |  | The addresses follow the pinned version, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_a_zip_with_a_file_outside_its_folder_is_refused` |  |  | A name that would land outside the build's folder stops the unpack before anything is written. |
| `test_emulator.py` | `test_ppsspps_command_names_the_build_in_use_and_the_shared_memory_stick` |  |  | PPSSPP on Windows keeps its memory stick beside its program, unless installed.txt there names another folder (its main.cpp): the command points each build at the app's own, written as PPSSPP writes it. |
| `test_emulator.py` | `test_the_log_ppsspp_is_asked_for` |  |  | The log ppsspp is asked for. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_ppsspp_tags_with_two_or_three_numbers` |  |  | Ppsspp tags with two or three numbers. |
| `test_emulator.py` | `test_a_newer_ppsspp_release` |  |  | A newer ppsspp release. |
| `test_emulator.py` | `test_the_releases_on_github` |  |  | The version manager's list: the Windows x64 zip of each release, with GitHub's SHA-256; a release without one (the other systems' files only) is left out. |
| `test_emulator.py` | `test_ppsspp_is_found_by_its_programs_name_and_ended_with_what_it_started` |  |  | Windows' list of processes: PPSSPP by its program's name in any case; end() ends what it started first. |
| `test_games.py` | `test_param_sfo_is_read` |  |  | Param sfo is read. |
| `test_games.py` | `test_ppsspps_own_folder` |  |  | PPSSPP's memory stick is in the app's own folder (%LOCALAPPDATA% is the temp folder's: conftest). |
| `test_games.py` | `test_an_iso_is_read` |  |  | An iso is read. |
| `test_games.py` | `test_a_cso_holds_the_same_iso` |  |  | A cso holds the same iso. |
| `test_games.py` | `test_a_cso_with_an_alignment` |  |  | A cso with an alignment. |
| `test_games.py` | `test_files_that_are_no_psp_games` |  |  | Files that are no psp games. |
| `test_games.py` | `test_a_chd_is_listed_under_its_name` |  |  | A chd is listed under its name. |
| `test_games.py` | `test_a_memory_stick_game_and_an_update` |  |  | A memory stick game and an update. |
| `test_games.py` | `test_a_title_with_line_breaks` |  |  | A title with line breaks. |
| `test_games.py` | `test_the_memory_stick_games` |  |  | The memory stick games. |
| `test_games.py` | `test_scan_finds_games_sorted_once_and_not_too_deep` |  |  | Scan finds games sorted once and not too deep. |
| `test_games.py` | `test_the_games_own_pictures` |  |  | The games own pictures. |
| `test_games.py` | `test_only_the_start_of_a_pbp_is_read` |  |  | The game after the PARAM.SFO can be a whole disc. |
| `test_games.py` | `test_a_pbp_part_by_name` |  |  | A pbp part by name. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_library.py` | `test_fixed_folders` |  |  | Fixed folders. |
| `test_library.py` | `test_removal_rows` |  |  | Removal rows. |
| `test_main_window.py` | `test_ppsspp_is_set_up_once_installed` |  |  | Once PPSSPP is installed, and while it does not run, the app turns its notice of a newer release off in ppsspp.ini (owner, 03-11-2026); the Log tab says so once, and nothing is written while PPSSPP runs. |
| `test_main_window.py` | `test_no_user_name_on_the_screen` |  |  | No user name on the screen (owner, 03-11-2026: the privacy rule, core's private): the memory stick and the game folders on the first step, and a message with a path in it. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_games` |  |  | Installed with games. |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The games are put in Games/PSP in the home folder, made when the app opens, and in Games/PSP on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or remembered any more. |
| `test_main_window.py` | `test_rename_files_needs_a_disc_image` |  |  | Rename files needs a disc image. |
| `test_main_window.py` | `test_a_chd_is_marked` |  |  | A chd is marked. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install downloads PPSSPP's zip off the window's thread and unpacks it into the build's folder. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_ppsspps_window` |  |  | PPSSPP settings: PPSSPP's own window, the build in use pointed at the app's memory stick and without a game; off until PPSSPP is installed. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | The managers' design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills under the header's, the tabs, in the suite's accent. |
| `test_main_window.py` | `test_a_newer_ppsspp_is_mentioned` |  |  | A newer ppsspp is mentioned. |
| `test_main_window.py` | `test_another_ppsspp_is_installed` |  |  | Another release than the app brings: the line stays the state, the tip says Install puts the app's in, and the log says it once. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_play_time_ppsspp_counts` |  |  | Play time, the last pill of the second row (owner, 18-11-2026: the header is full): all games together, from [PlayTime] in PPSSPP's settings, each game's time in the tip under its title. |
| `test_main_window.py` | `test_the_window_keeps_its_width` |  |  | The window's width (owner, 18-11-2026): 900 when it opens, which is also its narrowest, and what is in it asks for no more than the header's four pills do; the five tabs share the whole width, the last one up to the margin; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_the_screen_setting` |  |  | The Screen setting column (owner, 29-11-2026): Original or Fill screen per game, in the game's own settings beside ppsspp.ini; a game without one follows ppsspp.ini. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader does, and waits until PPSSPP runs. |
| `test_main_window.py` | `test_the_controller_state_beside_the_title` |  |  | Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list, looked at again every few seconds; a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_exit_ppsspp_is_on_while_ppsspp_runs_and_ends_it_at_once` |  |  | Exit PPSSPP (owner, 22-11-2026): the first button beside PPSSPP settings, on only while PPSSPP runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what PPSSPP printed (emulator.log beside it, which the play mode writes with PPSSPP's own log copied in: core's gamelog). |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_a_rename_says_what_old_shortcuts_do` |  |  | An old shortcut in Steam names the file, so it does not start a renamed game. |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_no_user_name_in_an_error_or_a_path` |  |  | A path the window shows has the user's folder as Windows writes it for anyone, never with the user's name. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running PPSSPP left some and said it was removed. |
| `test_play_mode.py` | `test_play_starts_ppsspp_with_the_game` |  |  | Play starts ppsspp with the game. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_ppsspp_that_cannot_start_is_an_error` |  |  | Ppsspp that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, PPSSPP's own log (the file its --log option names) is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_record.py` | `test_the_game_is_read_from_ppsspps_arguments` |  |  | The game is read from ppsspps arguments. |
| `test_record.py` | `test_the_log_and_the_keys_of_a_run` |  |  | PPSSPP adds to its log, so the last game's goes before a run: the emulator log copies in this run's only. |
| `test_record.py` | `test_the_title_is_the_games_own_else_the_files_name` |  |  | The title is the games own else the files name. |
| `test_rename_dialog.py` | `test_the_table_and_the_template` |  |  | The table and the template. |
| `test_rename_dialog.py` | `test_translation_and_pictures` |  |  | Translation and pictures. |
| `test_rename_dialog.py` | `test_rename_all` |  |  | Rename all. |
| `test_rename_dialog.py` | `test_a_name_that_is_taken` |  |  | A name that is taken. |
| `test_rename_dialog.py` | `test_without_pictures_the_label_says_which` |  |  | Without pictures the label says which. |
| `test_renamer.py` | `test_formatted_name_templates` |  |  | Formatted name templates. |
| `test_renamer.py` | `test_formatted_name_cleans_and_prefers_the_translation` |  |  | Formatted name cleans and prefers the translation. |
| `test_renamer.py` | `test_what_may_be_renamed` |  |  | What may be renamed. |
| `test_renamer.py` | `test_rename_file` |  |  | Rename file. |
| `test_saves.py` | `test_the_saves_are_read_from_their_folders` |  |  | The saves are read from their folders. |
| `test_saves.py` | `test_export_and_import_again` |  |  | Export and import again. |
| `test_saves.py` | `test_a_zip_with_the_files_at_the_top_takes_its_own_name` |  |  | A zip with the files at the top takes its own name. |
| `test_saves.py` | `test_what_is_no_save_is_refused` |  |  | What is no save is refused. |
| `test_saves.py` | `test_delete` |  |  | Delete. |
| `test_saves.py` | `test_the_tab_lists_the_saves_with_the_picture` |  |  | The tab lists the saves with the picture. |
| `test_saves.py` | `test_the_tab_exports_imports_and_deletes` |  |  | The tab exports imports and deletes. |
| `test_saves.py` | `test_nothing_is_changed_while_ppsspp_runs` |  |  | Nothing is changed while ppsspp runs. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_userdata.py` | `test_prepare_turns_the_notice_off_and_keeps_the_rest` |  |  | Prepare turns the notice off and keeps the rest. |
| `test_userdata.py` | `test_the_byte_order_mark_ppsspp_writes_is_kept` |  |  | PPSSPP writes the file with a UTF-8 byte order mark: the first section is still found behind it, and the mark stays. |
| `test_userdata.py` | `test_ini_lines` |  |  | Ini lines. |
| `test_userdata.py` | `test_a_games_screen_setting` |  |  | The Screen setting (owner, 29-11-2026) in the game's own settings: read as PPSSPP reads it, ppsspp.ini's while the game's file does not name it, [Graphics] while there is no layout section; written with every other line of an existing file kept, nothing brought along then. |

## apps/quickfix

61 tests in 8 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_tools` |  |  | The tools. |
| `test_app_log.py` | `test_the_group_without_the_account` |  |  | The group without the account. |
| `test_app_log.py` | `test_rescue` |  |  | Rescue. |
| `test_catalog.py` | `test_the_portal_lists_every_quickfix` |  |  | The portal lists every quickfix. |
| `test_catalog.py` | `test_the_groups_are_the_installers` |  |  | The groups are the installers. |
| `test_catalog.py` | `test_vulkaninfo_comes_from_lunarg_and_is_checked` |  |  | LunarG's own SHA-256 is compared before the download is unpacked. |
| `test_catalog.py` | `test_the_installer_checks_the_downloads_and_stays_in_its_folder` |  |  | GitHub's SHA-256 is compared before a download is unpacked or copied, a download without one is refused, and the tools go where the engine's Find-Tool looks. |
| `test_catalog.py` | `test_stress_ng_and_prime95_are_checked_where_core_unlock_looks` |  |  | Cygwin's SHA-512 and mersenne.org's SHA-256 are compared before a download is unpacked, stress-ng takes only its 12 files and must start from them, and Win Core Unlock looks in the tools folder they go to. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_is_the_suites_template_with_a_page_per_quickfix` |  |  | The window is the suites template with a page per quickfix. |
| `test_main_window.py` | `test_a_quickfixs_key_opens_its_page` |  |  | A quickfixs key opens its page. |
| `test_main_window.py` | `test_only_the_open_page_reads_and_never_on_the_timer` |  |  | Only the open page reads and never on the timer. |
| `test_pages.py` | `test_nothing_found_and_every_group_installs` |  |  | Nothing found and every group installs. |
| `test_pages.py` | `test_a_complete_group_is_installed` |  |  | A complete group is installed. |
| `test_pages.py` | `test_without_the_script_nothing_installs` |  |  | Without the script nothing installs. |
| `test_pages.py` | `test_a_terminal_that_does_not_open_is_said` |  |  | A terminal that does not open is said. |
| `test_pages.py` | `test_the_vulkan_sdk_opens_its_page` |  |  | The vulkan sdk opens its page. |
| `test_pages.py` | `test_rescue_turns_on_and_off` |  |  | Rescue turns on and off. |
| `test_pages.py` | `test_rescue_says_when_it_did_not_start` |  |  | Rescue says when it did not start. |
| `test_pages.py` | `test_a_shortcut_that_does_not_start_rescue_is_said_and_turn_on_repairs_it` |  |  | A shortcut that does not start rescue is said and turn on repairs it. |
| `test_pages.py` | `test_the_virtual_controller_needs_its_driver_then_turns_on_and_off` |  |  | The virtual controller needs its driver then turns on and off. |
| `test_pages.py` | `test_the_virtual_controller_says_what_went_wrong` |  |  | The virtual controller says what went wrong. |
| `test_perflog.py` | `test_the_command_names_the_group_and_the_user_by_sid` |  |  | The command names the group and the user by sid. |
| `test_perflog.py` | `test_not_a_member_offers_turn_on_only` |  |  | Not a member offers turn on only. |
| `test_perflog.py` | `test_turn_on_adds_the_user_and_asks_for_a_new_sign_in` |  |  | Turn on adds the user and asks for a new sign in. |
| `test_perflog.py` | `test_turn_off_removes_only_what_this_quickfix_added` |  |  | Turn off removes only what this quickfix added. |
| `test_perflog.py` | `test_a_declined_question_or_prompt_changes_nothing` |  |  | A declined question or prompt changes nothing. |
| `test_perflog.py` | `test_the_real_reading_needs_no_administrator` |  |  | The real reading needs no administrator. |
| `test_rescue.py` | `test_five_seconds_end_the_game_and_fifteen_restart_the_board` |  |  | Five seconds end the game and fifteen restart the board. |
| `test_rescue.py` | `test_a_slipping_thumb_does_not_start_the_count_over_and_letting_go_does` |  |  | A slipping thumb does not start the count over and letting go does. |
| `test_rescue.py` | `test_windows_is_asked_for_the_devices_only_when_its_list_changed` |  |  | Windows is asked for the devices only when its list changed. |
| `test_rescue.py` | `test_a_controller_that_leaves_while_held_counts_as_let_go` |  |  | A controller that leaves while held counts as let go. |
| `test_rescue.py` | `test_a_controller_that_cannot_be_read_is_tried_again` |  |  | A controller that cannot be read is tried again. |
| `test_rescue.py` | `test_the_pad_reads_the_newest_report_and_stops_its_motors` |  |  | The pad reads the newest report and stops its motors. |
| `test_rescue.py` | `test_every_program_in_a_games_folder_is_the_game` |  |  | Every program in a games folder is the game. |
| `test_rescue.py` | `test_without_one_the_program_that_fills_the_screen` |  |  | Without one the program that fills the screen. |
| `test_rescue.py` | `test_the_folders_of_epic_and_steam` |  |  | The folders of epic and steam. |
| `test_rescue.py` | `test_ending_says_what_it_ended` |  |  | Ending says what it ended. |
| `test_rescue.py` | `test_the_events_are_kept_without_names` |  |  | The events are kept without names. |
| `test_rescue.py` | `test_the_restart_closes_what_is_frozen` |  |  | The restart closes what is frozen. |
| `test_rescue.py` | `test_the_shortcut_starts_the_service` |  |  | The shortcut starts the service. |
| `test_rescue.py` | `test_running_is_the_services_event` |  |  | Running is the services event. |
| `test_rescue.py` | `test_the_service_loads_no_qt` |  |  | The service loads no qt. |
| `test_rescue.py` | `test_a_shortcut_that_does_not_start_this_app_is_reported` |  |  | A shortcut that does not start this app is reported. |
| `test_rescue.py` | `test_a_file_that_is_no_shortcut_is_no_problem` |  |  | A file that is no shortcut is no problem. |
| `test_state.py` | `test_tools_folder_is_the_suites` |  |  | Tools folder is the suites. |
| `test_state.py` | `test_a_tool_on_path_comes_first` |  |  | A tool on path comes first. |
| `test_state.py` | `test_a_tool_in_a_subfolder_of_the_tools_folder` |  |  | A tool in a subfolder of the tools folder. |
| `test_state.py` | `test_vulkaninfo_is_a_tool_as_the_others` |  |  | The GPU driver does not ship it anymore (owner, 01-01-2027): its tools folder is not looked in. |
| `test_state.py` | `test_the_script_beside_the_package_and_in_a_given_folder` |  |  | The script beside the package and in a given folder. |
| `test_vc.py` | `test_the_buttons_go_to_their_places` |  |  | The buttons go to their places. |
| `test_vc.py` | `test_the_sticks_and_triggers_keep_their_whole_range` |  |  | The sticks and triggers keep their whole range. |
| `test_vc.py` | `test_bluetooth_has_its_own_layout_and_its_short_report_is_left_out` |  |  | Bluetooth has its own layout and its short report is left out. |
| `test_vc.py` | `test_only_what_changed_is_passed_on` |  |  | Only what changed is passed on. |
| `test_vc.py` | `test_a_games_rumble_comes_back_and_says_when_ps_was_held` |  |  | A games rumble comes back and says when ps was held. |
| `test_vc.py` | `test_without_the_driver_it_says_why` |  |  | Without the driver it says why. |
| `test_vc.py` | `test_one_for_each_controller_while_it_is_turned_on` |  |  | One for each controller while it is turned on. |
| `test_vc.py` | `test_rescues_service_has_them` |  |  | Rescues service has them. |
| `test_vc.py` | `test_turn_on_and_turn_off` |  |  | Turn on and turn off. |
| `test_vc.py` | `test_the_setup_comes_with_the_app_and_is_checked_before_it_starts` |  |  | The setup comes with the app and is checked before it starts. |

## apps/quiz

37 tests in 5 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_round` |  |  | A round. |
| `test_app_log.py` | `test_a_damaged_score_file` |  |  | A damaged score file. |
| `test_main_window.py` | `test_the_pages_and_the_info_symbol` |  |  | The pages and the info symbol. |
| `test_main_window.py` | `test_the_categories` |  |  | The categories. |
| `test_main_window.py` | `test_a_round` |  |  | A round. |
| `test_main_window.py` | `test_the_number_keys_answer` |  |  | The number keys answer. |
| `test_main_window.py` | `test_true_or_false_has_two_answers_and_an_explanation` |  |  | True or false has two answers and an explanation. |
| `test_main_window.py` | `test_a_perfect_round_and_the_next` |  |  | A perfect round and the next. |
| `test_main_window.py` | `test_a_quick_quiz_saves_nothing` |  |  | A quick quiz saves nothing. |
| `test_main_window.py` | `test_the_time` |  |  | The time. |
| `test_main_window.py` | `test_a_pause` |  |  | A pause. |
| `test_main_window.py` | `test_escape_goes_one_step_back` |  |  | Escape goes one step back. |
| `test_main_window.py` | `test_the_scores_pause_a_round` |  |  | The scores pause a round. |
| `test_main_window.py` | `test_the_scores` |  |  | The scores. |
| `test_main_window.py` | `test_the_music` |  |  | The music. |
| `test_main_window.py` | `test_adding_to_steam_and_removing` |  |  | Adding to steam and removing. |
| `test_main_window.py` | `test_the_question_says_that_a_running_steam_closes` |  |  | The question says that a running steam closes. |
| `test_main_window.py` | `test_every_question_and_answer_has_its_room` |  |  | Every question and answer has its room. |
| `test_main_window.py` | `test_the_app_starts_with_the_suites_amber` |  |  | The app starts with the suites amber. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_quiz.py` | `test_the_shipped_questions_are_complete_and_answerable` |  |  | The shipped questions are complete and answerable. |
| `test_quiz.py` | `test_matching_categories` |  |  | Matching categories. |
| `test_quiz.py` | `test_a_round_scores_and_keeps_time` |  |  | A round scores and keeps time. |
| `test_quiz.py` | `test_skip_pause_and_running_out_of_time` |  |  | Skip pause and running out of time. |
| `test_quiz.py` | `test_a_category_runs_out_of_questions` |  |  | A category runs out of questions. |
| `test_quiz.py` | `test_a_perfect_round_then_the_next_and_the_results` |  |  | A perfect round then the next and the results. |
| `test_quiz.py` | `test_the_quick_quiz_is_short_and_not_saved` |  |  | The quick quiz is short and not saved. |
| `test_quiz.py` | `test_the_review_by_percentage` |  |  | The review by percentage. |
| `test_quiz.py` | `test_the_round_ends_when_the_penalty_takes_the_last_seconds` |  |  | The round ends when the penalty takes the last seconds. |
| `test_scores.py` | `test_rounds_add_scores_and_perfect_rounds_trophies` |  |  | Rounds add scores and perfect rounds trophies. |
| `test_scores.py` | `test_a_damaged_or_missing_file_is_an_empty_store` |  |  | A damaged or missing file is an empty store. |
| `test_scores.py` | `test_the_default_path_is_in_the_apps_suite_folder` |  |  | The default path is in the apps suite folder. |
| `test_steam_shortcut.py` | `test_the_entry_and_recognising_it` |  |  | The entry and recognising it. |
| `test_steam_shortcut.py` | `test_add_update_and_remove_for_every_user` |  |  | Add update and remove for every user. |
| `test_steam_shortcut.py` | `test_the_artwork_has_steams_sizes` |  |  | The artwork has steams sizes. |
| `test_steam_shortcut.py` | `test_refusals` |  |  | Refusals. |

## apps/rpcs3

118 tests in 12 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_app_log.py` | `test_the_account_is_never_written` |  |  | The account is never written. |
| `test_controllers.py` | `test_the_controllers_sdl_lists` |  |  | The controllers sdl lists. |
| `test_controllers.py` | `test_no_reader_is_no_answer` |  |  | No reader is no answer. |
| `test_emulator.py` | `test_the_pin_points_at_the_build` |  |  | The addresses follow the pinned build, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_rpcs3_updated_itself` |  |  | RPCS3's own update writes another build over the program it runs from, in the same folder. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_rpcs3s_command_and_its_shared_folder` |  |  | RPCS3 on Windows keeps its data beside its program: RPCS3_CONFIG_DIR gives every build one folder, RPCS3 in the app's own. |
| `test_emulator.py` | `test_the_variable_is_set_only_while_rpcs3_is_started` |  |  | A program the app starts afterward, such as Steam, does not inherit it; one set before stays as it was. |
| `test_emulator.py` | `test_the_runtime_rpcs3_needs` |  |  | The runtime rpcs3 needs. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_a_newer_rpcs3_landmark` |  |  | A newer rpcs3 landmark. |
| `test_emulator.py` | `test_the_newest_build_on_github` |  |  | The version manager offers RPCS3's newest build beside the pinned one: GitHub lists the thousands of builds by their tag, not by date, so only /releases/latest says which is newest. |
| `test_emulator.py` | `test_the_newest_build_beside_the_pinned_one` |  |  | A build from the version manager goes beside the pinned one; the one in use stays in use. |
| `test_games.py` | `test_param_sfo_is_read` |  |  | Param sfo is read. |
| `test_games.py` | `test_a_disc_game_and_an_installed_game` |  |  | A disc game and an installed game. |
| `test_games.py` | `test_a_title_with_line_breaks` |  |  | A title with line breaks. |
| `test_games.py` | `test_updates_and_unfinished_folders_are_not_games` |  |  | Updates and unfinished folders are not games. |
| `test_games.py` | `test_the_installed_games_and_those_rpcs3_knows` |  |  | The installed games and those rpcs3 knows. |
| `test_games.py` | `test_scan_finds_games_sorted_once_and_not_too_deep` |  |  | Scan finds games sorted once and not too deep. |
| `test_games.py` | `test_a_disc_game_needs_its_ps3_disc_sfb` |  |  | A disc game needs its ps3 disc sfb. |
| `test_games.py` | `test_the_games_own_pictures` |  |  | The games own pictures. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_library.py` | `test_fixed_folders_and_the_firmware_file` |  |  | Fixed folders and the firmware file. |
| `test_library.py` | `test_removal_rows` |  |  | Removal rows. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_firmware_and_games` |  |  | Installed with firmware and games. |
| `test_main_window.py` | `test_rpcs3_is_set_up_once_installed` |  |  | Before RPCS3 is installed nothing is written; then its GUI settings get what the app owns (its welcome dialog and its update check off) and, with a controller connected, player 1 goes on it as SDL names it. |
| `test_main_window.py` | `test_packages_installed_through_rpcs3_without_its_window` |  |  | Games Install runs RPCS3 headless once per file (--headless --installpkg; owner, 24-10-2026): the licenses first, then the packages, the updates last (a fake RPCS3 that writes RPCS3's log lines and the files RPCS3 would); the result comes from RPCS3's log and the state follows. |
| `test_main_window.py` | `test_what_an_install_says` |  |  | The message after an install: RPCS3's log first, the files that came when the log says nothing. |
| `test_main_window.py` | `test_each_games_screen` |  |  | The Screen setting column: 16:9 (RPCS3's default), 4:3 or Fill screen, kept in the game's own settings in RPCS3 (custom_configs); a file RPCS3 wrote keeps its other lines; nothing is written while RPCS3 runs. |
| `test_main_window.py` | `test_the_controller_state` |  |  | In the title row: whether a controller is connected, from SDL's list, looked at again every few seconds (owner, 24-10-2026: a controller switched off by its idle timer left a game without one); a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_play_time_in_the_header` |  |  | The time spent in all games together, as RPCS3 counts it in persistent_settings.dat (milliseconds per serial), with each game in the tip; a dash while there is none. |
| `test_main_window.py` | `test_rpcs3_updated_itself` |  |  | RPCS3's update wrote another build over the program the app installed, whose size build.json holds. |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The disc games are put in Games/PS3 in the home folder, made with its Firmware folder when the app opens, and in Games/PS3 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or remembered any more. |
| `test_main_window.py` | `test_the_firmware_is_taken_from_the_apps_folder` |  |  | A PUP put in Games/PS3/Firmware is given to RPCS3 by itself once RPCS3 is installed (owner, 03-11-2026): once per file as it is, not while RPCS3 runs, and not when its version is installed already. |
| `test_main_window.py` | `test_a_disc_game_rpcs3_cannot_start` |  |  | A disc game rpcs3 cannot start. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_install_needs_a_tar_that_reads_7z_and_rpcs3_its_runtime` |  |  | Windows 10's tar cannot unpack RPCS3's archive: Install says so and asks nothing. |
| `test_main_window.py` | `test_the_firmware_installed_through_rpcs3_without_its_window` |  |  | --headless --installfw (owner, 11-11-2026: RPCS3's window and its Success! |
| `test_main_window.py` | `test_rpcs3s_window` |  |  | RPCS3 settings: RPCS3's own window, the build in use with the app's RPCS3 folder and without a game, for what the app does not set; off until RPCS3 is installed. |
| `test_main_window.py` | `test_the_headless_runs_get_the_apps_rpcs3_folder` |  |  | RPCS3 without its window (the firmware, the packages) gets the app's RPCS3 folder in its environment, waited for to its end. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | The managers' design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills under the header's, the tabs, in the suite's accent. |
| `test_main_window.py` | `test_a_newer_rpcs3_is_mentioned` |  |  | A newer rpcs3 is mentioned. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_blueprint_layout` |  |  | The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also its narrowest, and what is in it asks for no more; Play time the last pill of the second row; the five tabs share the whole width, the last one up to the margin, with no line over them; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_rpcn_off_online_offline` |  |  | RPCN (owner, 18-11-2026: as BC-250 shadPS4 Manager's shadNet): the Account pill, the RPCN line with the name that signs in, and beside the app's state RPCN Off, Online when the server answers (asked, not signed in) or Offline. |
| `test_main_window.py` | `test_rpcn_from_rpcs3_while_it_runs` |  |  | While RPCS3 runs its log says whether it signed in; the server is not asked then. |
| `test_main_window.py` | `test_rpcn_set_up_from_the_window` |  |  | Rpcn set up from the window. |
| `test_main_window.py` | `test_another_build_installed_than_the_app_brings` |  |  | The RPCS3 line shows the state alone (owner, 07-11-2026), the box the installed version's landmark (owner, 24-10-2026: the box is not wide enough for the build), the advice in the tooltip and the log. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader does, and waits until RPCS3 runs. |
| `test_main_window.py` | `test_exit_rpcs3_is_on_while_rpcs3_runs_and_ends_it_at_once` |  |  | Exit RPCS3 (owner, 22-11-2026): the first button beside RPCS3 settings, on only while RPCS3 runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what RPCS3 printed (emulator.log beside it, which the play mode writes with RPCS3's own log copied in: core's gamelog). |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_clean_up_shares_the_second_row` |  |  | Four pills fill the second row, each a quarter; with Steam Clean up at its end the five share it (owner, 26-12-2026). |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_what_the_window_says_shows_no_user_name` |  |  | A path in the line under the tabs has the user's folder as Windows writes it for anyone. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running RPCS3 left some and said it was removed. |
| `test_play_mode.py` | `test_play_starts_rpcs3_with_the_game_and_its_folder` |  |  | Play starts rpcs3 with the game and its folder. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_rpcs3_that_cannot_start_is_an_error` |  |  | Rpcs3 that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, RPCS3's own log is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_play_mode.py` | `test_the_log_names_the_game_that_starts` |  |  | The app's log has the game's title before the game starts (View logs shows it). |
| `test_record.py` | `test_the_game_is_read_from_rpcs3s_arguments` |  |  | The game is read from rpcs3s arguments. |
| `test_record.py` | `test_the_log_and_the_keys_of_a_run` |  |  | RPCS3 writes its own log anew each time it starts: the emulator log copies in what this run writes. |
| `test_record.py` | `test_the_title_is_the_games_own_else_its_folders_name` |  |  | The title is the games own else its folders name. |
| `test_rpcn.py` | `test_the_password_as_rpcs3_derives_it` |  |  | The password as rpcs3 derives it. |
| `test_rpcn.py` | `test_create_an_account` |  |  | Create an account. |
| `test_rpcn.py` | `test_the_server_refuses_an_account` |  |  | The server refuses an account. |
| `test_rpcn.py` | `test_try_a_sign_in` |  |  | Try a sign in. |
| `test_rpcn.py` | `test_the_token_asked_for_again` |  |  | The token asked for again. |
| `test_rpcn.py` | `test_not_rpcn_another_version_or_no_server` |  |  | Not rpcn another version or no server. |
| `test_rpcn.py` | `test_a_packet_as_rpcs3_builds_it` |  |  | A packet as rpcs3 builds it. |
| `test_rpcn.py` | `test_server_address_name_and_token` |  |  | Server address name and token. |
| `test_rpcn.py` | `test_the_account_in_rpcs3s_own_files` |  |  | The account in rpcs3s own files. |
| `test_rpcn.py` | `test_what_rpcs3s_log_says_of_its_session` |  |  | What rpcs3s log says of its session. |
| `test_rpcn.py` | `test_the_account_window` |  |  | RPCN Account: the account as RPCS3 has it, a sign-in tried with the kept password, an account created with the typed one (derived, never as typed), and Save into RPCS3's own files, not while RPCS3 runs. |
| `test_rpcn.py` | `test_the_account_window_freed_after_an_unexpected_error` |  |  | The account window freed after an unexpected error. |
| `test_saves.py` | `test_the_saves_are_read_from_their_folders` |  |  | The saves are read from their folders. |
| `test_saves.py` | `test_export_and_import_again` |  |  | Export and import again. |
| `test_saves.py` | `test_a_zip_with_the_files_at_the_top_takes_its_own_name` |  |  | A zip with the files at the top takes its own name. |
| `test_saves.py` | `test_what_is_no_save_is_refused` |  |  | What is no save is refused. |
| `test_saves.py` | `test_delete` |  |  | Delete. |
| `test_saves.py` | `test_the_tab_lists_the_saves_with_the_picture` |  |  | The tab lists the saves with the picture. |
| `test_saves.py` | `test_the_tab_exports_imports_and_deletes` |  |  | The tab exports imports and deletes. |
| `test_saves.py` | `test_nothing_is_changed_while_rpcs3_runs` |  |  | Nothing is changed while rpcs3 runs. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_userdata.py` | `test_rpcs3s_folder_is_in_the_apps_folder` |  |  | RPCS3_CONFIG_DIR points every build at it (emulator.environment). |
| `test_userdata.py` | `test_vfs_yml_and_the_default_drives` |  |  | Vfs yml and the default drives. |
| `test_userdata.py` | `test_drives_moved_elsewhere` |  |  | RPCS3 on Windows writes a path with forward slashes (fs::get_config_dir). |
| `test_userdata.py` | `test_games_yml` |  |  | Games yml. |
| `test_userdata.py` | `test_the_firmware_version` |  |  | The firmware version. |
| `test_userdata.py` | `test_the_play_time_rpcs3_counted` |  |  | persistent_settings.dat: milliseconds per serial under [Playtime] (rounded up to whole seconds, as RPCS3 shows them), the last-played date under [LastPlayed] in RPCS3's ISO form or the older spelled-out ones. |
| `test_userdata.py` | `test_rpcs3s_gui_settings_get_what_the_app_owns` |  |  | No CurrentSettings.ini yet: the three keys in their sections. |
| `test_userdata.py` | `test_the_pad_file_for_player_1` |  |  | Player 1 on the first controller as SDL names it, with RPCS3's default SDL mapping; two controllers of one name are " 1" and " 2"; a pad file RPCS3 wrote is never touched, an empty one (RPCS3's keyboard fallback) is. |
| `test_userdata.py` | `test_a_games_screen_in_its_own_settings` |  |  | The screen choice in custom_configs/config_<serial>.yml: made from nothing, or two lines of a file RPCS3 wrote; read back, RPCS3's default without a file. |
| `test_userdata.py` | `test_packages_and_licenses_in_a_folder` |  |  | The folder's own files, by name, as RPCS3 takes them from a folder: not a subfolder's. |
| `test_userdata.py` | `test_a_packages_header` |  |  | The unencrypted header and metadata of a PKG file (the first 288 bytes of the owner's three Lumines Supernova packages): the content ID, and the PATCH flag that marks the game's update. |
| `test_userdata.py` | `test_what_rpcs3s_log_says_of_an_install` |  |  | The install lines RPCS3's main window writes to its log, read back; two runs' reports added up. |
| `test_userdata.py` | `test_what_rpcs3s_log_says_of_a_firmware_install` |  |  | The lines HandlePupInstallation writes, from a headless --installfw (owner, 11-11-2026). |
| `test_userdata.py` | `test_whether_rpcs3_runs_and_ending_it` |  |  | Windows' list of processes: RPCS3 by its program's name in any case; end() ends what it started first. |
| `test_userdata.py` | `test_the_version_a_pup_holds` |  |  | pup_version reads file 0x100 of a PUP as RPCS3 does (owner, 03-11-2026); anything else gives "". |

## apps/settings

63 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_apply_and_undo` |  |  | Apply and undo. |
| `test_app_log.py` | `test_what_windows_refuses` |  |  | What windows refuses. |
| `test_app_log.py` | `test_the_administrators_copy` |  |  | The administrators copy. |
| `test_board.py` | `test_all_off_and_back_leaves_what_windows_had` |  |  | All off and back leaves what windows had. |
| `test_board.py` | `test_it_puts_back_what_the_user_had_not_what_windows_has` |  |  | It puts back what the user had not what windows has. |
| `test_board.py` | `test_undo_leaves_alone_what_the_user_turned_off` |  |  | Undo leaves alone what the user turned off. |
| `test_board.py` | `test_a_change_counts_after_a_restart` |  |  | A change counts after a restart. |
| `test_board.py` | `test_a_process_without_a_name_is_nobodys` |  |  | Windows lists its idle process with an empty name: Widgets and the phone link then seemed to run (20-12-2026). |
| `test_board.py` | `test_back_in_the_same_start_waits_for_nothing` |  |  | Back in the same start waits for nothing. |
| `test_board.py` | `test_a_service_that_is_not_there_is_never_made` |  |  | A service that is not there is never made. |
| `test_board.py` | `test_what_windows_refuses_is_named` |  |  | What windows refuses is named. |
| `test_board.py` | `test_one_refusal_does_not_hold_back_the_others` |  |  | Windows refused one setting, and the app's first version skipped the rest (Windows on BC-250, 20-12-2026). |
| `test_board.py` | `test_a_missing_task_comes_with_the_next_change` |  |  | The first version turned the phone link off without its task. |
| `test_board.py` | `test_a_task_that_the_user_may_not_read_is_there` |  |  | Without it every Apply wrote the phone link again, with a question for an administrator (20-12-2026). |
| `test_board.py` | `test_the_tasks_command` |  |  | The tasks command. |
| `test_board.py` | `test_a_package_is_found_by_its_whole_name` |  |  | A package is found by its whole name. |
| `test_board.py` | `test_the_administrators_copy_takes_only_the_catalog` |  |  | The administrators copy takes only the catalog. |
| `test_board.py` | `test_a_broken_file_is_no_reason_to_stop` |  |  | A broken file is no reason to stop. |
| `test_board.py` | `test_this_pc_is_read_without_an_error` |  |  | Reads Windows itself, and changes nothing. |
| `test_board.py` | `test_the_power_button_counts_at_once` |  |  | A value of the power plan needs no restart: the box says Off at once, and Undo all puts Sleep back. |
| `test_board.py` | `test_game_bars_recording_needs_no_restart_and_no_administrator` |  |  | Windows turned it on again after a new GPU driver, and a benchmark ran with it (23-12-2026). |
| `test_board.py` | `test_the_power_button_is_read_off_this_pc` |  |  | The real power plan, read only: one of the five actions Windows has. |
| `test_board.py` | `test_a_program_goes_off_as_task_manager_does_it` |  |  | The odd first byte is off, and the program's own entry stays. |
| `test_board.py` | `test_an_updater_is_the_administrators_and_its_entry_the_users` |  |  | An updater is the administrators and its entry the users. |
| `test_board.py` | `test_the_parts_of_an_updater_go_off_and_come_back_as_they_were` |  |  | Google's tasks are for an administrator's eyes only, so its copy keeps a note of each part. |
| `test_board.py` | `test_one_part_that_windows_refuses_does_not_hold_back_the_others` |  |  | One part that windows refuses does not hold back the others. |
| `test_board.py` | `test_the_tasks_of_windows_are_read` |  |  | The tasks of windows are read. |
| `test_board.py` | `test_each_updater_takes_only_its_own_parts` |  |  | Each updater takes only its own parts. |
| `test_board.py` | `test_an_entry_has_a_name_for_the_user` |  |  | An entry has a name for the user. |
| `test_board.py` | `test_our_own_programs_and_windows_security_are_never_listed` |  |  | Our own programs and windows security are never listed. |
| `test_board.py` | `test_the_hypervisor_is_read_from_the_note_and_else_from_windows` |  |  | The hypervisor is read from the note and else from windows. |
| `test_board.py` | `test_the_plan_that_the_user_had_comes_back` |  |  | The plan that the user had comes back. |
| `test_board.py` | `test_this_pcs_power_plan_and_hypervisor_are_read` |  |  | This pcs power plan and hypervisor are read. |
| `test_board.py` | `test_memory_integrity_that_windows_never_turned_on_is_off` |  |  | Memory integrity that windows never turned on is off. |
| `test_board.py` | `test_the_links_of_a_package_are_made_and_go_away` |  |  | The links of a package are made and go away. |
| `test_board.py` | `test_the_data_tasks_are_paths_of_windows` |  |  | The data tasks are paths of windows. |
| `test_board.py` | `test_what_came_back_goes_off_again` |  |  | Game Bar's recording came back after a new GPU driver (Windows on BC-250, 23-12-2026). |
| `test_board.py` | `test_without_an_administrator_the_users_own_still_goes_off` |  |  | Without an administrator the users own still goes off. |
| `test_board.py` | `test_a_setting_that_the_user_turns_on_loses_its_pin` |  |  | A setting that the user turns on loses its pin. |
| `test_board.py` | `test_no_pin_no_wait` |  |  | No pin no wait. |
| `test_board.py` | `test_the_shortcut_is_there_only_with_a_pin` |  |  | The shortcut is there only with a pin. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_opens_with_every_setting_on` |  |  | The window opens with every setting on. |
| `test_main_window.py` | `test_a_switch_changes_nothing_by_itself` |  |  | A switch changes nothing by itself. |
| `test_main_window.py` | `test_apply_asks_once_and_undo_all_puts_it_back` |  |  | Apply asks once and undo all puts it back. |
| `test_main_window.py` | `test_no_administrator_changes_nothing` |  |  | No administrator changes nothing. |
| `test_main_window.py` | `test_the_users_own_setting_needs_no_administrator` |  |  | The users own setting needs no administrator. |
| `test_main_window.py` | `test_what_windows_refuses_is_said` |  |  | What windows refuses is said. |
| `test_main_window.py` | `test_restart_is_there_while_a_change_waits_and_asks_first` |  |  | Restart is there while a change waits and asks first. |
| `test_main_window.py` | `test_the_buttons_that_change_the_board_are_colored` |  |  | The buttons that change the board are colored. |
| `test_main_window.py` | `test_the_question_has_yes_no_and_cancel` |  |  | The question has yes no and cancel. |
| `test_main_window.py` | `test_every_text_fits_its_box` |  |  | Every text fits its box. |
| `test_main_window.py` | `test_every_box_and_button_fits_a_full_hd_screen` |  |  | Every box and button fits a full hd screen. |
| `test_main_window.py` | `test_game_bars_recording_goes_off_without_an_administrator` |  |  | Game bars recording goes off without an administrator. |
| `test_main_window.py` | `test_the_power_button_alone_needs_no_restart` |  |  | The power button alone needs no restart. |
| `test_main_window.py` | `test_three_pages_show_their_own_boxes` |  |  | Three pages show their own boxes. |
| `test_main_window.py` | `test_apply_takes_the_switches_of_every_page` |  |  | Apply takes the switches of every page. |
| `test_main_window.py` | `test_refresh_finds_what_starts_with_windows_now` |  |  | Refresh finds what starts with windows now. |
| `test_main_window.py` | `test_the_pin_keeps_a_setting_off` |  |  | The pin keeps a setting off. |
| `test_main_window.py` | `test_a_click_on_the_pin_is_no_click_on_the_switch` |  |  | A click on the pin is no click on the switch. |
| `test_main_window.py` | `test_a_part_that_windows_has_no_copy_of_comes_from_the_store` |  |  | A part that windows has no copy of comes from the store. |
| `test_main_window.py` | `test_the_pins_hover_text_has_the_suites_look` |  |  | It was Qt's own small one (owner, 31-12-2026). |

## apps/sftp

119 tests in 12 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_connecting_without_the_host` |  |  | Connecting without the host. |
| `test_app_log.py` | `test_transfers_are_counted_not_named` |  |  | Transfers are counted not named. |
| `test_app_log.py` | `test_the_settings` |  |  | The settings. |
| `test_app_logging.py` | `test_logs_to_file` |  |  | Logs to file. |
| `test_app_logging.py` | `test_the_log_writes_the_users_folders_as_home` |  |  | The home folder is anonymized in the log. |
| `test_app_logging.py` | `test_the_saved_log_level_counts_from_the_start` |  |  | The saved log level counts from the start. |
| `test_connection.py` | `test_connect_ssh_uses_strict_host_key_checking` |  |  | Connect ssh uses strict host key checking. |
| `test_connection.py` | `test_connect_ssh_compression_is_negotiated_by_connect_only` |  |  | Connect ssh compression is negotiated by connect only. |
| `test_connection.py` | `test_unknown_host_policy_reports_identity_and_key` |  |  | Unknown host policy reports identity and key. |
| `test_connection.py` | `test_save_trusted_host_key_adds_key_to_user_known_hosts` |  |  | Save trusted host key adds key to user known hosts. |
| `test_connection.py` | `test_connect_ssh_rejects_invalid_parameters` |  |  | Connect ssh rejects invalid parameters. |
| `test_connection.py` | `test_connect_ssh_closes_client_after_connection_failure` |  |  | Connect ssh closes client after connection failure. |
| `test_connection.py` | `test_connect_ssh_retries_on_failure` |  |  | Connect ssh retries on failure. |
| `test_connection.py` | `test_connect_ssh_does_not_retry_host_key_error` |  |  | Connect ssh does not retry host key error. |
| `test_connection.py` | `test_server_action_uses_only_approved_command` |  |  | Server action uses only approved command. |
| `test_connection.py` | `test_server_action_rejects_unrecognized_command` |  |  | Server action rejects unrecognized command. |
| `test_connection.py` | `test_server_action_reports_remote_errors` |  |  | Server action reports remote errors. |
| `test_connection.py` | `test_the_idna_codec_is_loaded_with_the_connection_module` |  |  | The idna codec is loaded with the connection module. |
| `test_connection.py` | `test_a_dropped_session_counts_as_a_lost_connection` |  |  | A dropped session counts as a lost connection. |
| `test_connection.py` | `test_a_refused_operation_is_not_a_lost_connection` |  |  | A refused operation is not a lost connection. |
| `test_connection.py` | `test_a_key_path_can_be_typed_as_the_app_shows_it` |  |  | A key path can be typed as the app shows it. |
| `test_format_datetime.py` | `test_format_datetime_iso_hms` |  |  | Test ISO date format with HH:MM:SS. |
| `test_format_datetime.py` | `test_format_datetime_iso_hm` |  |  | Test ISO date format with HH:MM. |
| `test_format_datetime.py` | `test_format_datetime_us_format` |  |  | Test US date format MM/DD/YYYY. |
| `test_format_datetime.py` | `test_format_datetime_eu_format` |  |  | Test EU date format DD/MM/YYYY. |
| `test_format_datetime.py` | `test_format_datetime_zero_timestamp` |  |  | Test that zero timestamp returns empty string. |
| `test_format_datetime.py` | `test_format_datetime_negative_timestamp` |  |  | Test that negative timestamp returns empty string. |
| `test_format_datetime.py` | `test_format_datetime_very_large_timestamp` |  |  | Test very large timestamps (far future). |
| `test_format_datetime.py` | `test_format_datetime_all_format_combinations` |  |  | Test all combinations of date and time formats. |
| `test_format_datetime.py` | `test_format_datetime_consistency` |  |  | Test that the same timestamp always formats the same way. |
| `test_format_size.py` | `test_format_size_auto_mode_bytes` |  |  | Auto mode: bytes without separator. |
| `test_format_size.py` | `test_format_size_auto_mode_kilobytes` |  |  | Auto mode: kilobytes. |
| `test_format_size.py` | `test_format_size_auto_mode_megabytes` |  |  | Auto mode: megabytes. |
| `test_format_size.py` | `test_format_size_auto_mode_gigabytes` |  |  | Auto mode: gigabytes. |
| `test_format_size.py` | `test_format_size_binary_mode` |  |  | Binary mode with KiB, MiB, GiB units. |
| `test_format_size.py` | `test_format_size_decimal_mode` |  |  | Decimal mode with KB, MB, GB units (1000-based). |
| `test_format_size.py` | `test_format_size_with_thousands_separator` |  |  | Test thousands separator in all modes. |
| `test_format_size.py` | `test_format_size_decimal_places` |  |  | Test different decimal place settings. |
| `test_format_size.py` | `test_format_size_zero` |  |  | Test zero size. |
| `test_format_size.py` | `test_format_size_negative` |  |  | Test negative size (should be treated as 0). |
| `test_format_size.py` | `test_format_size_large_numbers` |  |  | Test very large file sizes. |
| `test_local_host.py` | `test_status_reads_the_service_and_the_firewall_rule` |  |  | Status reads the service and the firewall rule. |
| `test_local_host.py` | `test_status_without_openssh_server` |  |  | Status without openssh server. |
| `test_local_host.py` | `test_the_state_is_asked_of_the_service_by_its_name` |  |  | The state is asked of the service by its name. |
| `test_local_host.py` | `test_start_and_stop_run_as_an_administrator` |  |  | Start and stop run as an administrator. |
| `test_local_host.py` | `test_set_reads_the_state_again_or_says_why_it_failed` |  |  | Set reads the state again or says why it failed. |
| `test_local_host.py` | `test_the_tab_shows_the_local_state_and_its_button` |  |  | The tab shows the local state and its button. |
| `test_main_window.py` | `test_the_window_has_four_pages_in_the_suites_template` |  |  | The window has four pages in the suites template. |
| `test_main_window.py` | `test_connect_without_a_host_opens_the_connection_page` |  |  | Connect without a host opens the connection page. |
| `test_main_window.py` | `test_the_settings_are_in_the_menu_and_reach_the_queue_and_the_lists` |  |  | The settings are in the menu and reach the queue and the lists. |
| `test_main_window.py` | `test_the_settings_fit_on_the_smallest_screen_of_the_suite` |  |  | The settings fit on the smallest screen of the suite. |
| `test_main_window.py` | `test_closing_asks_while_a_transfer_waits` |  |  | Closing asks while a transfer waits. |
| `test_main_window.py` | `test_the_log_symbol_lights_after_an_error_and_goes_with_its_window` |  |  | The log symbol lights after an error and goes with its window. |
| `test_main_window.py` | `test_a_window_deleted_without_its_destroyed_signal_leaves_no_handler_behind` |  |  | Python's garbage collector can delete a window before its destroyed signal reaches the logger: the next error then neither signals the deleted watch nor keeps the other handlers from the line. |
| `test_main_window.py` | `test_a_profile_fills_in_the_details_and_another_detail_leaves_it` |  |  | A profile fills in the details and another detail leaves it. |
| `test_main_window.py` | `test_each_detail_is_typed_in_a_dialog_of_its_own` |  |  | Each detail is typed in a dialog of its own. |
| `test_main_window.py` | `test_a_profile_is_saved_without_the_password_and_deleted_after_a_question` |  |  | A profile is saved without the password and deleted after a question. |
| `test_main_window.py` | `test_the_server_managers_old_profiles_join_the_list_once` |  |  | The server managers old profiles join the list once. |
| `test_main_window.py` | `test_an_unreadable_list_of_profiles_is_an_empty_list_and_a_line_in_the_log` |  |  | An unreadable list of profiles is an empty list and a line in the log. |
| `test_main_window.py` | `test_the_window_says_that_the_profiles_could_not_be_read` |  |  | The window says that the profiles could not be read. |
| `test_main_window.py` | `test_the_password_dialog_says_what_is_missing` |  |  | The password dialog says what is missing. |
| `test_main_window.py` | `test_unsafe_password_is_advice_and_does_not_block_connection` |  |  | Unsafe password is advice and does not block connection. |
| `test_main_window.py` | `test_unknown_host_prompt_only_saves_after_yes` |  |  | Unknown host prompt only saves after yes. |
| `test_main_window.py` | `test_a_message_shows_a_servers_text_as_it_is` |  |  | A message shows a servers text as it is. |
| `test_main_window.py` | `test_server_status_updates_its_box_and_button` |  |  | Server status updates its box and button. |
| `test_main_window.py` | `test_the_service_button_does_what_the_state_asks_for` |  |  | The service button does what the state asks for. |
| `test_main_window.py` | `test_unknown_server_status_disables_start_stop_button` |  |  | Unknown server status disables start stop button. |
| `test_main_window.py` | `test_save_waits_until_the_hosts_settings_are_loaded` |  |  | An empty editor never goes over the host's settings. |
| `test_main_window.py` | `test_server_status_after_action_runs_action_then_checks_state` |  |  | Server status after action runs action then checks state. |
| `test_main_window.py` | `test_worker_is_kept_alive_until_its_thread_finishes` |  |  | Worker is kept alive until its thread finishes. |
| `test_main_window.py` | `test_the_local_list_has_folders_first_and_sorts_by_a_column` |  |  | The local list has folders first and sorts by a column. |
| `test_main_window.py` | `test_what_was_chosen_stays_chosen_when_the_same_folder_is_read_again` |  |  | What was chosen stays chosen when the same folder is read again. |
| `test_main_window.py` | `test_the_buttons_follow_the_connection_and_what_is_chosen` |  |  | The buttons follow the connection and what is chosen. |
| `test_main_window.py` | `test_a_right_click_has_the_large_menu_of_the_new_design` |  |  | A right click has the large menu of the new design. |
| `test_main_window.py` | `test_delete_asks_first_and_names_what_goes` |  |  | Delete asks first and names what goes. |
| `test_main_window.py` | `test_upload_queues_every_selected_row_but_the_parent` |  |  | Upload queues every selected row but the parent. |
| `test_main_window.py` | `test_download_goes_to_the_folder_of_this_pc` |  |  | Download goes to the folder of this pc. |
| `test_main_window.py` | `test_local_rows_drag_as_file_urls` |  |  | Local rows drag as file urls. |
| `test_main_window.py` | `test_files_dropped_on_the_remote_list_are_copied_while_connected` |  |  | Files dropped on the remote list are copied while connected. |
| `test_main_window.py` | `test_existing_targets_ask_once_when_the_answer_holds_for_the_rest` |  |  | Existing targets ask once when the answer holds for the rest. |
| `test_main_window.py` | `test_an_existing_target_is_overwritten_or_skipped_as_the_dialog_says` |  |  | An existing target is overwritten or skipped as the dialog says. |
| `test_main_window.py` | `test_a_lost_connection_reconnects_to_the_same_folder_and_keeps_the_queue` |  |  | A lost connection reconnects to the same folder and keeps the queue. |
| `test_main_window.py` | `test_a_failed_reconnect_fails_the_queue_and_says_so` |  |  | A failed reconnect fails the queue and says so. |
| `test_main_window.py` | `test_a_missing_local_folder_keeps_the_folder_that_was_shown` |  |  | A missing local folder keeps the folder that was shown. |
| `test_main_window.py` | `test_the_local_folder_shows_no_user_name_and_reads_back` |  |  | Rule 52: the field shows the user's folders as %USERPROFILE% and the like, and the list still reads them. |
| `test_main_window.py` | `test_the_focus_passing_the_folder_line_reads_nothing` |  |  | The focus passing the folder line reads nothing. |
| `test_main_window.py` | `test_the_transfers_page_shows_one_list_at_a_time` |  |  | The transfers page shows one list at a time. |
| `test_main_window.py` | `test_nothing_is_drawn_each_second_while_the_transfers_page_is_not_looked_at` |  |  | Nothing is drawn each second while the transfers page is not looked at. |
| `test_main_window.py` | `test_the_log_names_a_detail_and_never_what_it_is` |  |  | The log names a detail and never what it is. |
| `test_main_window.py` | `test_a_cut_off_transfer_reconnects_and_the_next_one_waits` |  |  | Also when the page reads something at that moment: then it connects again once that ends. |
| `test_profiles.py` | `test_profile_store_persists_connection_details_without_credentials` |  |  | Profile store persists connection details without credentials. |
| `test_profiles.py` | `test_saving_a_profile_replaces_the_existing_profile` |  |  | Saving a profile replaces the existing profile. |
| `test_profiles.py` | `test_profile_store_deletes_selected_profile` |  |  | Profile store deletes selected profile. |
| `test_profiles.py` | `test_profile_store_reports_malformed_profile_file` |  |  | Profile store reports malformed profile file. |
| `test_settings.py` | `test_round_trip` |  |  | Round trip. |
| `test_settings.py` | `test_missing_or_corrupt_gives_defaults` |  |  | Missing or corrupt gives defaults. |
| `test_settings.py` | `test_invalid_rejected` |  |  | Invalid rejected. |
| `test_settings.py` | `test_new_settings_validated` |  |  | New settings validated. |
| `test_settings.py` | `test_keepalive_interval` |  |  | Keepalive interval. |
| `test_settings.py` | `test_view_hidden_files` |  |  | View hidden files. |
| `test_settings.py` | `test_size_format` |  |  | Size format. |
| `test_settings.py` | `test_sound_on_transfer_complete` |  |  | Sound on transfer complete. |
| `test_settings.py` | `test_a_start_folder_that_is_gone_keeps_every_setting` |  |  | The folder can be on a drive that is not in. |
| `test_sshd_config.py` | `test_read` |  |  | Read. |
| `test_sshd_config.py` | `test_write_validates_and_adds_newline` |  |  | Write validates and adds newline. |
| `test_sshd_config.py` | `test_write_failure_raises` |  |  | Write failure raises. |
| `test_state.py` | `test_files_live_in_folders_named_after_the_app` |  |  | Files live in folders named after the app. |
| `test_state.py` | `test_settings_are_loaded_applied_and_kept` |  |  | Settings are loaded applied and kept. |
| `test_state.py` | `test_invalid_settings_are_refused_and_not_applied` |  |  | Invalid settings are refused and not applied. |
| `test_state.py` | `test_dialog_shows_a_settings_error_and_stays_open` |  |  | Dialog shows a settings error and stays open. |
| `test_state.py` | `test_password_requirements` |  |  | Password requirements. |
| `test_state.py` | `test_beep_is_qts` |  |  | Beep is qts. |
| `test_transfers.py` | `test_round_trip` |  |  | Round trip. |
| `test_transfers.py` | `test_progress_reports_bytes` |  |  | Progress reports bytes. |
| `test_transfers.py` | `test_skip_existing` |  |  | Skip existing. |
| `test_transfers.py` | `test_download_rejects_traversal` |  |  | Download rejects traversal. |
| `test_transfers.py` | `test_delete_local_and_symlink` |  |  | Delete local and symlink. |
| `test_transfers.py` | `test_delete_remote_tree` |  |  | Delete remote tree. |
| `test_transfers.py` | `test_sanitize_filename` |  |  | Sanitize filename. |

## apps/shadps4

162 tests in 17 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_app_log.py` | `test_the_account_is_never_written` |  |  | The account is never written. |
| `test_cli.py` | `test_open_reads_header_and_sfo` |  |  | Open reads header and sfo. |
| `test_cli.py` | `test_full_extraction` |  |  | Full extraction. |
| `test_cli.py` | `test_cli_extracts_into_title_id_folder` |  |  | Cli extracts into title id folder. |
| `test_cli.py` | `test_version_is_the_apps` |  |  | Version is the apps. |
| `test_cli.py` | `test_cli_rejects_non_pkg` |  |  | Cli rejects non pkg. |
| `test_compare.py` | `test_run_compare_counts_and_report` |  |  | Run compare counts and report. |
| `test_compare.py` | `test_run_compare_without_hash_ignores_content` |  |  | Run compare without hash ignores content. |
| `test_compare.py` | `test_compare_main_rejects_missing_folder` |  |  | Compare main rejects missing folder. |
| `test_compare.py` | `test_summarize_delta` |  |  | Summarize delta. |
| `test_compare.py` | `test_compare_delta_main_writes_out` |  |  | Compare delta main writes out. |
| `test_compare.py` | `test_window_compare_report_delta` |  |  | Window compare report delta. |
| `test_compare.py` | `test_window_compare_report_delta_cancel` |  |  | Window compare report delta cancel. |
| `test_crypto.py` | `test_decrypt_pfs_matches_reference_implementation` |  |  | Decrypt pfs matches reference implementation. |
| `test_crypto.py` | `test_aes_cbc_decrypt_copies_partial_tail` |  |  | Aes cbc decrypt copies partial tail. |
| `test_crypto.py` | `test_pfs_gen_crypto_key_layout` |  |  | Pfs gen crypto key layout. |
| `test_crypto.py` | `test_rsa_pkcs1v15_roundtrip` |  |  | Rsa pkcs1v15 roundtrip. |
| `test_crypto.py` | `test_rsa_invalid_padding_returns_none` |  |  | Rsa invalid padding returns none. |
| `test_emulator.py` | `test_the_pin_points_at_the_release` |  |  | The addresses follow the pinned nightly, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_the_builds_on_github` |  |  | The version manager's list: the Windows SDL zip of each release and of the pre-release, with GitHub's SHA-256; one is unpacked as the pinned release is. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_zip_without_the_program_or_damaged` |  |  | A zip without the program or damaged. |
| `test_emulator.py` | `test_a_zip_with_a_name_outside_its_folder_writes_nothing` |  |  | A zip with a name outside its folder writes nothing. |
| `test_emulator.py` | `test_the_runtime_shadps4_needs` |  |  | The runtime shadps4 needs. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_the_newest_nightly` |  |  | Install's build and the window's news: GitHub's nightly, not a stable release beside it. |
| `test_emulator.py` | `test_install_takes_what_github_names` |  |  | The newest nightly GitHub names is downloaded and put in use; already there, it is put in use alone. |
| `test_extract.py` | `test_a_package_says_what_it_is` |  |  | A package says what it is. |
| `test_extract.py` | `test_a_game_is_unpacked_into_its_ids_folder` |  |  | A game is unpacked into its ids folder. |
| `test_extract.py` | `test_an_update_goes_beside_its_game_and_is_replaced_only_when_asked` |  |  | An update goes beside its game and is replaced only when asked. |
| `test_extract.py` | `test_files_that_fail_are_counted_and_named` |  |  | Files that fail are counted and named. |
| `test_extract.py` | `test_the_packages_waiting_in_the_game_folders` |  |  | The packages dropped in the game folders (owner, 30-10-2026: the manager takes care of them): a game whose title ID is not unpacked, an update its game lacks (that version), the games first; no add-on, no file that is no package. |
| `test_extract.py` | `test_a_package_is_placed_beside_itself_an_update_beside_its_game` |  |  | A package is placed beside itself an update beside its game. |
| `test_extract.py` | `test_every_package_is_listed_and_whether_it_is_unpacked` |  |  | Every package is listed and whether it is unpacked. |
| `test_extract.py` | `test_a_stopped_unpacking_leaves_nothing` |  |  | A stopped unpacking leaves nothing. |
| `test_extract.py` | `test_a_package_that_missed_files_waits_and_replaces_its_folder` |  |  | The game is in a folder of another name than its ID. |
| `test_extract_dialog.py` | `test_preview_shows_sfo_and_icon` |  |  | Preview shows sfo and icon. |
| `test_extract_dialog.py` | `test_package_given_when_it_opens_or_later` |  |  | Package given when it opens or later. |
| `test_extract_dialog.py` | `test_extract_guardrail_and_preview_only` |  |  | Extract guardrail and preview only. |
| `test_extract_dialog.py` | `test_an_update_goes_beside_its_game` |  |  | An update goes beside its game. |
| `test_extract_dialog.py` | `test_preview_only_is_no_extraction` |  |  | Preview only is no extraction. |
| `test_extract_dialog.py` | `test_salvage_mode_is_passed_to_the_worker` |  |  | Salvage mode is passed to the worker. |
| `test_extract_dialog.py` | `test_rename_to_content_id` |  |  | Rename to content id. |
| `test_extract_dialog.py` | `test_right_click_on_the_icon_offers_the_menu` |  |  | Right click on the icon offers the menu. |
| `test_extract_dialog.py` | `test_empty_inputs_warn_instead_of_starting` |  |  | Empty inputs warn instead of starting. |
| `test_extract_dialog.py` | `test_the_output_is_a_game_folder` |  |  | No folder used before: the first game folder; the note says whether the game will show up. |
| `test_extract_dialog.py` | `test_the_last_output_folder_comes_first` |  |  | The last output folder comes first. |
| `test_extract_dialog.py` | `test_no_closing_while_it_extracts` |  |  | Its thread would be destroyed under it: Esc does nothing, closing says to wait. |
| `test_extract_dialog.py` | `test_the_crash_marker_lives_while_it_is_open` |  |  | The crash marker lives while it is open. |
| `test_extract_dialog.py` | `test_extract_pkg_is_another_package` |  |  | Extract pkg is another package. |
| `test_extract_dialog.py` | `test_an_extracted_game_shows_up` |  |  | Extract PKG on the game folders: the extraction into the first one, and the games found again after. |
| `test_extract_dialog.py` | `test_a_later_package_goes_into_the_open_window` |  |  | A later package goes into the open window. |
| `test_extract_dialog.py` | `test_a_package_dropped_on_the_window` |  |  | A package dropped on the window. |
| `test_extract_dialog.py` | `test_without_cryptography_it_says_what_to_do` |  |  | Without cryptography it says what to do. |
| `test_extract_dialog.py` | `test_several_packages_are_extracted_one_after_the_other` |  |  | Browse (or a drop) with several packages: the first is loaded, the rest wait, games before updates, and Extract PKG runs through them into the same folder, the log running on. |
| `test_extract_dialog.py` | `test_packages_dropped_or_given_later_join_the_queue` |  |  | Packages dropped or given later join the queue. |
| `test_games.py` | `test_param_sfo_is_read` |  |  | Param sfo is read. |
| `test_games.py` | `test_a_game_from_its_param_sfo_or_its_folder` |  |  | A game from its param sfo or its folder. |
| `test_games.py` | `test_updates_mods_and_add_ons_are_not_games` |  |  | Updates mods and add ons are not games. |
| `test_games.py` | `test_scan_finds_games_sorted_once_and_not_too_deep` |  |  | Scan finds games sorted once and not too deep. |
| `test_games.py` | `test_an_update_beside_its_game_is_left_out` |  |  | An update beside its game is left out. |
| `test_games.py` | `test_a_game_with_its_update_in_it_is_a_game` |  |  | Dumped from a PS4 with the update installed: param.sfo says "gp", and there is no other game with its ID (LUMINES REMASTERED, CUSA11624, on the owner's board, 14-10-2026). |
| `test_games.py` | `test_the_games_own_pictures` |  |  | The games own pictures. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_games.py` | `test_the_id_of_a_games_own_settings` |  |  | As shadPS4 names custom_configs/<Id>.json: nine characters of CONTENT_ID from the eighth on, else TITLE_ID. |
| `test_library.py` | `test_fixed_folders` |  |  | Fixed folders. |
| `test_library.py` | `test_removal_rows` |  |  | Removal rows. |
| `test_main_window.py` | `test_before_installing` |  |  | The first step is on the page that opens: Install; the rest waits for shadPS4. |
| `test_main_window.py` | `test_the_pages_and_their_buttons` |  |  | The pages and their buttons. |
| `test_main_window.py` | `test_a_build_is_named_short` |  |  | A build is named short. |
| `test_main_window.py` | `test_installed_with_games` |  |  | Installed with games. |
| `test_main_window.py` | `test_system_modules_are_taken_from_the_apps_folder` |  |  | The .sprx files put in Games/PS4/Modules are copied into shadPS4's module folder when the window opens and on Refresh, only what is new or changed (owner, 03-11-2026); the state follows at once. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_another_version_installed_than_the_app_brings` |  |  | Install is on when GitHub's newest nightly is another build (owner, 28-11-2026: the nightly builds). |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The games are put in Games/PS4 in the home folder, made with its Modules folder when the app opens, and in Games/PS4 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); shadPS4's own game folders (config.json) are made the same, so its own window lists the games too, not while it runs. |
| `test_main_window.py` | `test_the_screen_setting_of_each_game` |  |  | How a game fills the screen (owner, 29-11-2026: full-screen mode): what its own settings in shadPS4 hold, else config.json's mode; a choice is written into the game's own settings, never while shadPS4 runs. |
| `test_main_window.py` | `test_the_play_time_of_each_game` |  |  | As shadPS4 counts it in play_time.txt (H:MM:SS and the last start per ID), and all games together. |
| `test_main_window.py` | `test_the_line_says_when_no_controller_is_there` |  |  | Looked at every few seconds, only while the window has the focus (owner, 24-10-2026: a controller switched off by its idle timer left a game without one). |
| `test_main_window.py` | `test_the_missing_runtime_is_said_once` |  |  | shadPS4's Windows build needs the Visual C++ runtime: the window names the files missing, once. |
| `test_main_window.py` | `test_the_quit_hotkeys_are_set_up_and_logged` |  |  | The quit hotkeys are set up and logged. |
| `test_main_window.py` | `test_shadps4s_window` |  |  | shadPS4 settings opens shadPS4's own window (Big Picture): the build in use, started in the folder that holds shadPS4's own folder. |
| `test_main_window.py` | `test_the_log_page` |  |  | What the window says goes to the Logs page with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_empties_the_log` |  |  | The log file emptied, the older ones beside it removed and the page emptied with them. |
| `test_main_window.py` | `test_every_page_fits` |  |  | At the TV's size and the smallest one: no page asks for more room than the window has. |
| `test_main_window.py` | `test_a_newer_shadps4_is_mentioned` |  |  | GitHub's newest nightly, when it is not the build in use: its box is framed, and Install puts it in. |
| `test_main_window.py` | `test_shadnet_set_up_from_the_window` |  |  | Shadnet set up from the window. |
| `test_main_window.py` | `test_shadnet_not_saved_while_shadps4_runs` |  |  | Shadnet not saved while shadps4 runs. |
| `test_main_window.py` | `test_shadnet_window_freed_after_an_unexpected_error` |  |  | Shadnet window freed after an unexpected error. |
| `test_main_window.py` | `test_shadnet_off_online_offline` |  |  | Shadnet off online offline. |
| `test_main_window.py` | `test_shadnet_from_shadps4_while_it_runs` |  |  | Shadnet from shadps4 while it runs. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Delete (owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_delete_offers_the_package` |  |  | Delete on the Packages page (owner, 11-11-2026: a package that cannot be unpacked needs a way out): the keep window offers the .pkg file; Cancel keeps it, Delete marked deletes it and the row goes. |
| `test_main_window.py` | `test_packages_in_a_game_folder_wait_as_rows_and_unpack_all_takes_the_game_first` |  |  | A .pkg put in a game folder (owner, 05-11-2026, as the Windows Portable Suite's): a row on the Packages page. |
| `test_main_window.py` | `test_clean_up_steam_takes_out_every_shortcut_of_the_app` |  |  | Clean up Steam (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_steam_says_why_steam_was_not_changed` |  |  | Clean up steam says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_delete_takes_the_games_old_shortcut_out_of_steam_too` |  |  | Delete takes the games old shortcut out of steam too. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, and waits until shadPS4 runs. |
| `test_main_window.py` | `test_the_versions_menu` |  |  | Versions lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder, with its questions in the window's look. |
| `test_main_window.py` | `test_uninstall_asks_first` |  |  | Uninstall asks first. |
| `test_main_window.py` | `test_cancel_stops_the_unpacking` |  |  | Unpack is Cancel while packages unpack: it stops between two files, the half-made folder goes and the package stays, still waiting; closing the window meanwhile asks first. |
| `test_main_window.py` | `test_exit_shadps4_is_on_while_shadps4_runs_and_ends_it_at_once` |  |  | On only while shadPS4 runs (owner, 22-11-2026); a click ends it with no question and the line says so. |
| `test_main_window.py` | `test_shadps4_processes_are_found_and_ended_with_what_they_started` |  |  | The matcher finds shadPS4's process; end() ends what it started first, then shadPS4. |
| `test_main_window.py` | `test_the_logs_page_shows_the_emulators_log_too` |  |  | Two buttons choose the app's log or what shadPS4 printed (owner, 26-11-2026; emulator.log beside it, which the play mode writes: core's gamelog). |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running shadPS4 left some and said it was removed. |
| `test_pkg.py` | `test_sanitize_file_name` |  |  | Sanitize file name. |
| `test_pkg.py` | `test_find_pfsc_offset_priorities` |  |  | Find pfsc offset priorities. |
| `test_pkg.py` | `test_decompress_pfsc_roundtrip` |  |  | Decompress pfsc roundtrip. |
| `test_pkg.py` | `test_pkg_header_parse_offsets` |  |  | Pkg header parse offsets. |
| `test_play_mode.py` | `test_the_game_in_shadps4s_arguments` |  |  | The game in shadps4s arguments. |
| `test_play_mode.py` | `test_play_starts_shadps4_with_the_game` |  |  | Play starts shadps4 with the game. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_shadps4_that_cannot_start_is_an_error` |  |  | Shadps4 that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, shadPS4's own log is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_play_mode.py` | `test_the_emulator_log_copies_the_log_this_run_writes` |  |  | shadPS4 writes shad_log.txt, or with a log per game <the game's ID>.log: both are candidates, nothing else. |
| `test_play_mode.py` | `test_the_log_names_the_game_that_starts` |  |  | The app's log has the game's title before the game starts (View logs shows it). |
| `test_psf.py` | `test_psf_parse` |  |  | Psf parse. |
| `test_psf.py` | `test_psf_rejects_garbage` |  |  | Psf rejects garbage. |
| `test_saves.py` | `test_the_saves_are_read_from_their_folders` |  |  | The saves are read from their folders. |
| `test_saves.py` | `test_export_and_import_again` |  |  | Export and import again. |
| `test_saves.py` | `test_what_is_no_save_is_refused` |  |  | What is no save is refused. |
| `test_saves.py` | `test_delete_takes_the_games_folder_with_its_last_save` |  |  | Delete takes the games folder with its last save. |
| `test_saves.py` | `test_the_page_lists_the_saves_under_their_games` |  |  | The page lists the saves under their games. |
| `test_saves.py` | `test_the_page_exports_imports_and_deletes` |  |  | The page exports imports and deletes. |
| `test_saves.py` | `test_nothing_is_changed_while_shadps4_runs` |  |  | Nothing is changed while shadps4 runs. |
| `test_shadnet.py` | `test_create_an_account` |  |  | Create an account. |
| `test_shadnet.py` | `test_the_server_refuses_an_account` |  |  | The server refuses an account. |
| `test_shadnet.py` | `test_try_a_sign_in` |  |  | Try a sign in. |
| `test_shadnet.py` | `test_not_shadnet_another_version_or_no_server` |  |  | Not shadnet another version or no server. |
| `test_shadnet.py` | `test_a_packet_as_shadps4_builds_it` |  |  | A packet as shadps4 builds it. |
| `test_shadnet.py` | `test_server_address_and_name` |  |  | Server address and name. |
| `test_shadnet.py` | `test_the_server_answers_without_a_sign_in` |  |  | The server answers without a sign in. |
| `test_shadnet.py` | `test_shadps4s_session_from_its_newest_log` |  |  | Shadps4s session from its newest log. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_userdata.py` | `test_game_folders_and_module_folder` |  |  | Game folders and module folder. |
| `test_userdata.py` | `test_a_config_that_is_not_what_was_expected` |  |  | A config that is not what was expected. |
| `test_userdata.py` | `test_modules` |  |  | Modules. |
| `test_userdata.py` | `test_the_users_and_shadnet` |  |  | The users and shadnet. |
| `test_userdata.py` | `test_saving_shadnet_changes_only_its_settings` |  |  | Saving shadnet changes only its settings. |
| `test_userdata.py` | `test_saving_shadnet_before_shadps4_ran_or_for_no_user` |  |  | Saving shadnet before shadps4 ran or for no user. |
| `test_userdata.py` | `test_shadnet_in_the_network_section` |  |  | shadPS4 0.20.0 keeps shadNet's settings in Network and takes them from General only while Network does not have them; once it saved its config, General has none. |
| `test_userdata.py` | `test_whether_shadps4_runs_and_its_end` |  |  | Whether shadps4 runs and its end. |
| `test_userdata.py` | `test_shadps4s_own_folder_is_the_apps` |  |  | Every build starts in the folder above it, so shadPS4 takes it as its portable folder. |
| `test_userdata.py` | `test_the_quit_hotkeys` |  |  | The quit hotkeys. |
| `test_userdata.py` | `test_one_setting_written_the_rest_kept` |  |  | write_config sets one key as shadPS4 writes the file (indented by two, no newline at the end); a missing file is made, an unreadable one is never written over. |
| `test_userdata.py` | `test_a_game_folder_taken_out` |  |  | A game folder taken out. |
| `test_userdata.py` | `test_modules_copied_from_a_folder` |  |  | Modules copied from a folder. |
| `test_userdata.py` | `test_play_time_as_shadps4_writes_it` |  |  | play_time.txt as shadPS4 0.20.0 writes it, from the owner's board (24-10-2026). |
| `test_userdata.py` | `test_sync_modules_copies_what_is_new_or_changed` |  |  | The modules put in Games/PS4/Modules go into shadPS4's folder once (owner, 03-11-2026); a changed one again. |
| `test_userdata.py` | `test_set_game_folders_writes_install_dirs` |  |  | Set game folders writes install dirs. |
| `test_userdata.py` | `test_a_games_screen_setting` |  |  | The Screen setting (owner, 29-11-2026) in the game's own settings, custom_configs/<Id>.json: without one the game gets config.json's mode under the shortcut's -f true, Full screen only for shadPS4's "Fullscreen"; a choice writes GPU.full_screen (and the mode) and keeps every other key. |

## apps/ssd

46 tests in 5 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_a_drive_and_its_speed` |  |  | A drive and its speed. |
| `test_app_log.py` | `test_windows_that_lists_nothing` |  |  | Windows that lists nothing. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_recorded_drive_on_the_drive_page` |  |  | The recorded drive on the drive page. |
| `test_main_window.py` | `test_the_recorded_drive_on_the_speed_page` |  |  | The recorded drive on the speed page. |
| `test_main_window.py` | `test_several_drives_have_a_button_each_and_the_choice_stays_on_refresh` |  |  | Several drives have a button each and the choice stays on refresh. |
| `test_main_window.py` | `test_the_actions_follow_the_last_drive` |  |  | No empty place between the drives and the actions, whatever the number of drives. |
| `test_main_window.py` | `test_more_drives_than_buttons_are_stepped_through` |  |  | More drives than buttons are stepped through. |
| `test_main_window.py` | `test_a_warning_is_told_and_frames_the_health` |  |  | A warning is told and frames the health. |
| `test_main_window.py` | `test_partly_read_and_no_drive_and_windows_not_answering` |  |  | Partly read and no drive and windows not answering. |
| `test_main_window.py` | `test_the_threaded_read_reports_back` |  |  | The threaded read reports back. |
| `test_main_window.py` | `test_the_window_reads_the_drives_only_when_asked` |  |  | Rule 2: a tick of the window's clock asks Windows nothing about the drives. |
| `test_main_window.py` | `test_the_firmware_button_opens_the_makers_page_or_a_search` |  |  | The owner, 07-12-2026: Windows has no firmware catalog, so the button links to the maker's page. |
| `test_main_window.py` | `test_the_serial_shows_only_in_its_dialog` |  |  | The serial shows only in its dialog. |
| `test_main_window.py` | `test_the_board_holding_the_drive_back_is_orange` |  |  | The board holding the drive back is orange. |
| `test_main_window.py` | `test_measuring_shows_the_speeds_per_drive` |  |  | Measuring shows the speeds per drive. |
| `test_main_window.py` | `test_the_test_goes_in_the_apps_folder_when_it_is_on_the_drive` |  |  | The test goes in the apps folder when it is on the drive. |
| `test_main_window.py` | `test_the_camera_saves_the_window_as_a_png` |  |  | The camera saves the window as a png. |
| `test_main_window.py` | `test_a_screenshot_that_cannot_be_written_says_so` |  |  | A screenshot that cannot be written says so. |
| `test_main_window.py` | `test_screenshot_names_never_overwrite` |  |  | Screenshot names never overwrite. |
| `test_main_window.py` | `test_the_free_space_counts_each_volume_once` |  |  | D:\ is also mounted in a folder. |
| `test_main_window.py` | `test_nothing_overlaps_on_a_small_screen` |  |  | Nothing overlaps on a small screen. |
| `test_main_window.py` | `test_no_linux_words_in_the_about_text` |  |  | No linux words in the about text. |
| `test_rated.py` | `test_rated_speeds` |  |  | Rated speeds. |
| `test_rated.py` | `test_every_entry_is_a_pattern_with_sane_speeds` |  |  | Every entry is a pattern with sane speeds. |
| `test_smart.py` | `test_the_recorded_drive` |  |  | A Samsung SSD 9100 PRO 2TB as Windows gave it on 07-12-2026: percentage used 1, so health 99. |
| `test_smart.py` | `test_the_serial_is_not_in_the_drives_repr` |  |  | The serial is not in the drives repr. |
| `test_smart.py` | `test_the_label_never_holds_the_serial` |  |  | The label never holds the serial. |
| `test_smart.py` | `test_sizes_in_decimal_units` |  |  | Sizes in decimal units. |
| `test_smart.py` | `test_a_pcie_links_name_and_what_it_carries` |  |  | A pcie links name and what it carries. |
| `test_smart.py` | `test_only_nvme_drives_are_listed_by_their_number` |  |  | The owner, 07-12-2026: NVMe only. |
| `test_smart.py` | `test_a_port_that_reports_its_link` |  |  | A port that reports its link. |
| `test_smart.py` | `test_health_stops_at_zero_and_warnings_are_named` |  |  | Health stops at zero and warnings are named. |
| `test_smart.py` | `test_a_health_log_windows_does_not_give` |  |  | A health log windows does not give. |
| `test_smart.py` | `test_windows_listing_nothing_is_an_error` |  |  | Windows listing nothing is an error. |
| `test_smart.py` | `test_the_descriptor_and_the_nvme_version` |  |  | The descriptor and the nvme version. |
| `test_smart.py` | `test_the_makers_firmware_page_or_a_search` |  |  | The makers firmware page or a search. |
| `test_smart.py` | `test_the_free_space_counts_each_volume_once` |  |  | A volume mounted at D:\ and in a folder counts once, by its first mount path. |
| `test_smart.py` | `test_the_protocol_query_and_its_answer` |  |  | The protocol query and its answer. |
| `test_speedtest.py` | `test_the_apps_folder_when_it_is_on_the_drive` |  |  | The apps folder when it is on the drive. |
| `test_speedtest.py` | `test_else_a_writable_mount_path_and_none_unmounted` |  |  | Else a writable mount path and none unmounted. |
| `test_speedtest.py` | `test_the_default_folder_is_the_apps_own` |  |  | LOCALAPPDATA is a temp folder (conftest): the test file goes in the suite's folder for the app. |
| `test_speedtest.py` | `test_it_measures_and_leaves_nothing_behind` |  |  | It measures and leaves nothing behind. |
| `test_speedtest.py` | `test_a_slow_drive_stops_at_the_limit` |  |  | A slow drive stops at the limit. |
| `test_speedtest.py` | `test_not_enough_space_or_no_folder` |  |  | Not enough space or no folder. |

## apps/turing

89 tests in 8 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_the_screen_comes_and_goes` |  |  | The screen comes and goes. |
| `test_app_log.py` | `test_the_settings` |  |  | The settings. |
| `test_app_log.py` | `test_the_weather_without_its_place` |  |  | The weather without its place. |
| `test_autostart.py` | `test_on_and_off` |  |  | On and off. |
| `test_autostart.py` | `test_the_program_it_starts` |  |  | The release's own program; from the checkout, core's checkout_start(). |
| `test_autostart.py` | `test_windows_writes_the_shortcut` |  |  | Windows writes the shortcut. |
| `test_frames.py` | `test_everything_without_a_previous_frame` |  |  | Everything without a previous frame. |
| `test_frames.py` | `test_nothing_when_equal` |  |  | Nothing when equal. |
| `test_frames.py` | `test_one_pixel` |  |  | One pixel. |
| `test_frames.py` | `test_near_rows_share_a_rectangle` |  |  | Near rows share a rectangle. |
| `test_frames.py` | `test_far_rows_get_their_own` |  |  | Far rows get their own. |
| `test_frames.py` | `test_the_rectangles_cover_every_change` |  |  | The rectangles cover every change. |
| `test_link.py` | `test_resets_then_connects_and_sends_only_changes` |  |  | Resets then connects and sends only changes. |
| `test_link.py` | `test_stop_without_switching_off` |  |  | Stop without switching off. |
| `test_link.py` | `test_no_screen` |  |  | No screen. |
| `test_link.py` | `test_a_port_another_program_has_open` |  |  | A port another program has open. |
| `test_link.py` | `test_the_reason_is_windows_own_words` |  |  | The reason is windows own words. |
| `test_link.py` | `test_unplugged_screen_is_reset_and_drawn_again` |  |  | Unplugged screen is reset and drawn again. |
| `test_main_window.py` | `test_starts_the_link_and_sends_a_frame` |  |  | Starts the link and sends a frame. |
| `test_main_window.py` | `test_states` |  |  | States. |
| `test_main_window.py` | `test_the_frame_is_the_picture_as_drawn` |  |  | The frame is the picture as drawn. |
| `test_main_window.py` | `test_a_larger_screen_gets_frames_of_its_size` |  |  | A larger screen gets frames of its size. |
| `test_main_window.py` | `test_landscape_is_turned_for_the_screen` |  |  | Landscape is turned for the screen. |
| `test_main_window.py` | `test_everything_fits_in_a_low_window` |  |  | Everything fits in a low window. |
| `test_main_window.py` | `test_the_last_update_has_a_box` |  |  | The last update has a box. |
| `test_main_window.py` | `test_settings_go_to_the_link_and_are_kept` |  |  | Settings go to the link and are kept. |
| `test_main_window.py` | `test_a_brightness_between_the_steps_is_kept` |  |  | A brightness between the steps is kept. |
| `test_main_window.py` | `test_autostart_and_quit` |  |  | Autostart and quit. |
| `test_main_window.py` | `test_a_shortcut_windows_did_not_write` |  |  | A shortcut windows did not write. |
| `test_main_window.py` | `test_it_rests_without_a_screen_while_nobody_looks` |  |  | It rests without a screen while nobody looks. |
| `test_main_window.py` | `test_the_line_under_the_title_reads_no_sensor_itself` |  |  | The line under the title reads no sensor itself. |
| `test_main_window.py` | `test_started_minimized_it_opens_as_it_was_left` |  |  | Started minimized it opens as it was left. |
| `test_main_window.py` | `test_look` |  |  | Look. |
| `test_main_window.py` | `test_a_picture_is_chosen_from_a_file` |  |  | A picture is chosen from a file. |
| `test_main_window.py` | `test_a_file_that_is_no_picture_is_refused` |  |  | A file that is no picture is refused. |
| `test_main_window.py` | `test_the_text_at_the_top_is_tried_while_typed` |  |  | The text at the top is tried while typed. |
| `test_main_window.py` | `test_network_interface` |  |  | Network interface. |
| `test_main_window.py` | `test_a_chosen_interface_that_is_gone_is_kept` |  |  | A chosen interface that is gone is kept. |
| `test_main_window.py` | `test_a_place_is_searched_and_its_weather_shown` |  |  | A place is searched and its weather shown. |
| `test_main_window.py` | `test_a_name_nobody_knows` |  |  | A name nobody knows. |
| `test_main_window.py` | `test_an_unexpected_error_in_the_search_is_shown` |  |  | An unexpected error in the search is shown. |
| `test_main_window.py` | `test_a_search_that_ends_after_its_dialog_closed` |  |  | A search that ends after its dialog closed. |
| `test_main_window.py` | `test_weather_tile_off_sends_nothing` |  |  | Weather tile off sends nothing. |
| `test_main_window.py` | `test_the_weather_tile_without_a_place_says_so` |  |  | The weather tile without a place says so. |
| `test_main_window.py` | `test_weather_failure_keeps_the_last` |  |  | Weather failure keeps the last. |
| `test_main_window.py` | `test_an_unexpected_error_in_the_weather_is_shown` |  |  | The weather job raised what it does not catch: the page says so and when it asks again, as with Open-Meteo down. |
| `test_main_window.py` | `test_a_theme_is_tried_in_the_window_only` |  |  | A theme is tried in the window only. |
| `test_main_window.py` | `test_own_colours` |  |  | Own colours. |
| `test_main_window.py` | `test_clock` |  |  | Clock. |
| `test_main_window.py` | `test_save_picture_and_report` |  |  | Save picture and report. |
| `test_main_window.py` | `test_the_log_never_has_the_place` |  |  | The log never has the place. |
| `test_render.py` | `test_tiles_in_the_screens_order` |  |  | Tiles in the screens order. |
| `test_render.py` | `test_every_tile_with_missing_values` |  |  | Every tile with missing values. |
| `test_render.py` | `test_the_gpus_memory_without_its_size` |  |  | The gpus memory without its size. |
| `test_render.py` | `test_the_clock_and_the_fan_of_the_boards_driver` |  |  | The clock and the fan of the boards driver. |
| `test_render.py` | `test_memory` |  |  | Memory. |
| `test_render.py` | `test_draw_and_turn` |  |  | Draw and turn. |
| `test_render.py` | `test_rgb565_little_endian` |  |  | Rgb565 little endian. |
| `test_render.py` | `test_rgb565_of_an_odd_width_has_no_padding` |  |  | Rgb565 of an odd width has no padding. |
| `test_render.py` | `test_temperature_tiles` |  |  | Temperature tiles. |
| `test_render.py` | `test_weather_tile` |  |  | Weather tile. |
| `test_render.py` | `test_a_long_place_name_gives_way_to_the_detail` |  |  | The caption is cut short with an ellipsis where it would run into the detail beside it (02-11-2026, the Windows Portable Suite's Smart Screen): the detail stays whole, so the two never overlap. |
| `test_render.py` | `test_every_weather_icon_is_drawn` |  |  | Every weather icon is drawn. |
| `test_render.py` | `test_clock_follows_summer_and_winter_time` |  |  | Clock follows summer and winter time. |
| `test_render.py` | `test_clock_in_12_hours_and_the_date` |  |  | Clock in 12 hours and the date. |
| `test_render.py` | `test_offsets_with_minutes` |  |  | Offsets with minutes. |
| `test_render.py` | `test_the_date_goes_under_the_time` |  |  | The date goes under the time. |
| `test_render.py` | `test_own_colours` |  |  | Own colours. |
| `test_render.py` | `test_report_has_every_value` |  |  | Report has every value. |
| `test_render.py` | `test_every_theme_and_a_picture` |  |  | Every theme and a picture. |
| `test_render.py` | `test_a_long_header_text_leaves_room_for_the_time` |  |  | A long header text leaves room for the time. |
| `test_render.py` | `test_the_chips_power_has_a_tile_of_its_own` |  |  | AMD's driver gives the whole chip's power; without it the tile shows a dash. |
| `test_render.py` | `test_no_tile_for_what_windows_does_not_give` |  |  | No VRM, rail or 12 V input tile: a setting from before keeps only the tiles there are. |
| `test_screen.py` | `test_command_packs_four_10_bit_values` |  |  | Command packs four 10 bit values. |
| `test_screen.py` | `test_brightness_runs_from_255_darkest_to_0_brightest` |  |  | Brightness runs from 255 darkest to 0 brightest. |
| `test_screen.py` | `test_orientation_command_names_the_screen_size` |  |  | Orientation command names the screen size. |
| `test_screen.py` | `test_hello_tells_the_model` |  |  | Hello tells the model. |
| `test_screen.py` | `test_start_sets_portrait_and_switches_on` |  |  | Start sets portrait and switches on. |
| `test_screen.py` | `test_draw_sends_the_rectangle_row_by_row` |  |  | Draw sends the rectangle row by row. |
| `test_screen.py` | `test_find_by_usb_id` |  |  | Find by usb id. |
| `test_screen.py` | `test_find_nothing` |  |  | Find nothing. |
| `test_screen.py` | `test_windows_own_usb_list` |  |  | Every plugged-in USB device, without an administrator; a PC without them gives an empty list. |
| `test_screen.py` | `test_a_port_windows_does_not_have` |  |  | A port windows does not have. |
| `test_screen.py` | `test_reset_floods_the_command_byte` |  |  | Reset floods the command byte. |
| `test_weather.py` | `test_search` |  |  | Search. |
| `test_weather.py` | `test_current` |  |  | Current. |
| `test_weather.py` | `test_icons` |  |  | Icons. |
| `test_weather.py` | `test_place_round_trip` |  |  | Place round trip. |
| `test_weather.py` | `test_fetch_failures_say_what_happened` |  |  | Fetch failures say what happened. |

## apps/upscaler

81 tests in 8 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_acquire.py` | `test_latest_release_parses_github_json` |  |  | Latest release parses github json. |
| `test_acquire.py` | `test_latest_release_takes_helixsrs_own_zip` |  |  | A release also has HelixSR Scaler's zip, whichever comes first. |
| `test_acquire.py` | `test_update_status` |  |  | Update status. |
| `test_acquire.py` | `test_download_verifies_checksum` |  |  | Download verifies checksum. |
| `test_acquire.py` | `test_download_retries_a_busy_server` |  |  | Download retries a busy server. |
| `test_acquire.py` | `test_download_gives_up_after_five_tries` |  |  | Download gives up after five tries. |
| `test_acquire.py` | `test_download_cancel_during_the_pause` |  |  | Download cancel during the pause. |
| `test_acquire.py` | `test_parse_pins_and_extract` |  |  | Parse pins and extract. |
| `test_acquire.py` | `test_the_pins_skip_the_second_compiler` |  |  | The table also pins dxc2609 for HLX FSR 4, which comes built: dxc is the first one. |
| `test_acquire.py` | `test_extract_zip_rejects_traversal` |  |  | Extract zip rejects traversal. |
| `test_acquire.py` | `test_unpack_prerequisites` |  |  | In helixsr-setup.ps1's layout: dxc\dxc.exe, python\python.exe with numpy beside it. |
| `test_acquire.py` | `test_needed_pins` |  |  | Needed pins. |
| `test_acquire.py` | `test_find_dlss_dlls` |  |  | Find dlss dlls. |
| `test_acquire.py` | `test_setup_worker_end_to_end` |  |  | HLX FSR 4 comes built; the builder builds HLX DLSS's network into HelixSR/helixsr.dll, without frame generation and without the game installer of helixsr-setup.ps1. |
| `test_acquire.py` | `test_setup_worker_uses_local_dlss_and_cached_tools` |  |  | Setup worker uses local dlss and cached tools. |
| `test_acquire.py` | `test_a_failed_build_keeps_hlx_fsr_4` |  |  | The build is for HelixSR Scaler: HLX FSR 4 is ready all the same, with the reason in the warning. |
| `test_acquire.py` | `test_setup_worker_checksum_failure_keeps_nothing` |  |  | Setup worker checksum failure keeps nothing. |
| `test_acquire.py` | `test_setup_worker_refuses_a_release_without_hlx` |  |  | Setup worker refuses a release without hlx. |
| `test_acquire.py` | `test_setup_worker_release_error` |  |  | Setup worker release error. |
| `test_acquire.py` | `test_update_check_covers_only_helixsr` |  |  | Update check covers only helixsr. |
| `test_acquire.py` | `test_the_newest_release_of_the_supported_major` |  |  | The app sets up the latest HelixSR only (owner, 08-12-2026) and says when a later major is out that it does not. |
| `test_acquire.py` | `test_setup_worker_refuses_another_major` |  |  | Setup worker refuses another major. |
| `test_acquire.py` | `test_setup_worker_needs_free_space` |  |  | Setup worker needs free space. |
| `test_acquire.py` | `test_setup_worker_checks_the_release_zip` |  |  | Setup worker checks the release zip. |
| `test_acquire.py` | `test_the_native_vulkan_kernels` |  |  | An option, off by default (owner, 20-11-2026): --vulkan to the builder. |
| `test_acquire.py` | `test_the_builders_python` |  |  | As helixsr-setup.ps1 runs the builder: the embeddable Python, once numpy is beside it. |
| `test_acquire.py` | `test_the_builder_runs_without_a_console` |  |  | Its output goes to the log, so no console window opens for it. |
| `test_app_log.py` | `test_into_a_game_and_out_again` |  |  | Into a game and out again. |
| `test_app_log.py` | `test_why_it_did_not_go_in` |  |  | Why it did not go in. |
| `test_app_log.py` | `test_a_setup_that_fails_leaves_its_last_lines` |  |  | A setup that fails leaves its last lines. |
| `test_app_log.py` | `test_the_settings_and_the_latest_release` |  |  | The settings and the latest release. |
| `test_deploy.py` | `test_find_game_dlls` |  |  | Find game dlls. |
| `test_deploy.py` | `test_deploy_and_remove_round_trip` |  |  | Deploy and remove round trip. |
| `test_deploy.py` | `test_redeploy_keeps_real_original` |  |  | Redeploy keeps real original. |
| `test_deploy.py` | `test_a_game_that_put_its_file_back` |  |  | A game that put its file back. |
| `test_deploy.py` | `test_deploy_errors` |  |  | Deploy errors. |
| `test_deploy.py` | `test_remove_refuses_foreign_dll` |  |  | Remove refuses foreign dll. |
| `test_deploy.py` | `test_deployment_state_detects_problems` |  |  | Deployment state detects problems. |
| `test_deploy.py` | `test_deployment_state_after_switching_releases` |  |  | A payload replaced by another release: deployments of an older one are older, of a newer one newer. |
| `test_games.py` | `test_a_game_that_put_its_own_dll_back` |  |  | A game update or Steam's file check puts the game's DLL back and leaves HelixSR's backup: Original restored, not an older build, and Update older games puts HelixSR back without touching the backup. |
| `test_games.py` | `test_update_older_builds` |  |  | Update older builds. |
| `test_games.py` | `test_a_newer_build_is_left_alone` |  |  | Deployments of a newer release than the payload (an older release imported by hand) are not updated. |
| `test_games.py` | `test_game_scan_states_and_targets` |  |  | Game scan states and targets. |
| `test_games.py` | `test_steam_app_ids` |  |  | Steam app ids. |
| `test_games.py` | `test_game_running` |  |  | A game runs when an .exe of its folder is in Windows' list of processes, whatever the case of its name. |
| `test_games.py` | `test_scan_can_be_cancelled` |  |  | Scan can be cancelled. |
| `test_games.py` | `test_steam_tools_are_not_games` |  |  | Steam tools are not games. |
| `test_helixsr3.py` | `test_the_release_for_helixsr_scaler` |  |  | Kept whole in the payload (hard links where it can), ready once HLX DLSS carries the network. |
| `test_helixsr3.py` | `test_the_release_from_the_zip` |  |  | The release from the zip. |
| `test_helixsr3.py` | `test_helixsr_scaler_through_the_bridge` |  |  | Helixsr scaler through the bridge. |
| `test_helixsr3.py` | `test_the_bridge_needs_the_setups_python` |  |  | The bridge needs the setups python. |
| `test_helixsr3.py` | `test_the_bridge_says_no` |  |  | The bridge says no. |
| `test_helixsr3.py` | `test_a_helixsr_scaler_deployment` |  |  | Its state from the install record and HLX DLSS in the game; an older build updates through the bridge. |
| `test_helixsr3.py` | `test_the_vulkan_kernels_from_the_build_record` |  |  | The payload says from the builder's record whether HLX DLSS's Vulkan kernels were built. |
| `test_main_window.py` | `test_the_three_pages` |  |  | The three pages. |
| `test_main_window.py` | `test_the_info_text_names_the_users_folders_by_their_names` |  |  | The privacy rule (owner, 03-11-2026): %LOCALAPPDATA% and %APPDATA%, never the user's name. |
| `test_main_window.py` | `test_without_steam_and_without_helixsr` |  |  | Without steam and without helixsr. |
| `test_main_window.py` | `test_the_games_with_fsr_come_first` |  |  | Steam's own folders are left out, and the games without FSR 3.1 are muted, with HelixSR Scaler. |
| `test_main_window.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_main_window.py` | `test_run_a_game` |  |  | HelixSR goes in first, asked for only the first time. |
| `test_main_window.py` | `test_enter_on_a_game_goes_to_its_button` |  |  | A controller's A is Enter in a list: it starts nothing by itself. |
| `test_main_window.py` | `test_which_dll` |  |  | A game with several DLLs: the usual ones, or only the one chosen. |
| `test_main_window.py` | `test_helixsr_that_is_not_on_the_list_can_be_taken_out` |  |  | Helixsr that is not on the list can be taken out. |
| `test_main_window.py` | `test_helixsr_scaler` |  |  | Helixsr scaler. |
| `test_main_window.py` | `test_a_game_from_another_folder` |  |  | Listed and chosen, not started by the app, and there again the next time. |
| `test_main_window.py` | `test_update_older_games` |  |  | Update older games. |
| `test_main_window.py` | `test_forget_leaves_the_game_alone` |  |  | Forget leaves the game alone. |
| `test_main_window.py` | `test_a_newer_release` |  |  | The box says so, and the portal's notice gets it. |
| `test_main_window.py` | `test_the_switches_are_kept` |  |  | The switches are kept. |
| `test_main_window.py` | `test_the_dlss_file` |  |  | The dlss file. |
| `test_main_window.py` | `test_the_setup_builds_and_imports` |  |  | The setup builds and imports. |
| `test_main_window.py` | `test_how_far_the_setup_is` |  |  | How far the setup is. |
| `test_main_window.py` | `test_closing_stops_the_setup_only_when_agreed` |  |  | Closing stops the setup only when agreed. |
| `test_payload.py` | `test_status_of_empty_folder` |  |  | Status of empty folder. |
| `test_payload.py` | `test_hlx_is_recognized` |  |  | Hlx is recognized. |
| `test_payload.py` | `test_import_a_release` |  |  | HLX FSR 4 and the notices come in, from the extracted folder, a folder around it or the zip. |
| `test_payload.py` | `test_import_refuses_a_release_without_hlx` |  |  | Import refuses a release without hlx. |
| `test_payload.py` | `test_import_refuses_what_is_no_release` |  |  | Import refuses what is no release. |
| `test_store_steam.py` | `test_store_round_trip` |  |  | Store round trip. |
| `test_store_steam.py` | `test_store_tolerates_garbage` |  |  | Store tolerates garbage. |
| `test_store_steam.py` | `test_steam_libraries_and_games` |  |  | Steam libraries and games. |

## apps/vita3k

90 tests in 11 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_controllers.py` | `test_the_controllers_sdl_lists` |  |  | The controllers sdl lists. |
| `test_controllers.py` | `test_no_reader_is_no_answer` |  |  | No reader is no answer. |
| `test_emulator.py` | `test_the_pin_points_at_the_build` |  |  | The addresses follow the pinned build, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_build_stays_beside_it` |  |  | Install puts the pinned build in use; another build stays, one click away in the version manager. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_the_builds_on_github` |  |  | The version manager's list: the Windows x86_64 archive of each build, with GitHub's SHA-256; a build without one is left out, and so is a tag that is no build number. |
| `test_emulator.py` | `test_another_build_beside_the_pinned_one` |  |  | A build from the version manager: checked against GitHub's SHA-256, not in use until Use; replaced() goes by its own size once it is in use. |
| `test_emulator.py` | `test_another_build_written_over_the_one_installed` |  |  | A program of another size in the build's folder is no longer the build installed. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_vita3ks_command_and_its_shared_folder` |  |  | Vita3K on Windows keeps its data beside its program: a portable junction in the build in use gives every build the app's one Vita3K folder. |
| `test_emulator.py` | `test_the_junction_is_made_once_and_mended` |  |  | A junction to the folder stays as it is; one to another folder is made again; a real portable folder is the build's own and stays. |
| `test_emulator.py` | `test_a_junction_that_cannot_be_made_is_an_error` |  |  | A junction that cannot be made is an error. |
| `test_emulator.py` | `test_the_runtime_vita3k_needs` |  |  | The runtime vita3k needs. |
| `test_emulator.py` | `test_vita3k_is_found_by_its_program` |  |  | Vita3K.exe in Windows' list of processes, in any case; another program is not Vita3K. |
| `test_emulator.py` | `test_a_newer_vita3k_build` |  |  | A newer vita3k build. |
| `test_games.py` | `test_read_sfo` |  |  | Read sfo. |
| `test_games.py` | `test_a_game_as_vita3k_shows_it` |  |  | A game as vita3k shows it. |
| `test_games.py` | `test_what_is_not_a_game` |  |  | What is not a game. |
| `test_games.py` | `test_the_installed_games` |  |  | The installed games. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_library.py` | `test_fixed_folder_and_the_firmware_files` |  |  | Fixed folder and the firmware files. |
| `test_library.py` | `test_removal_rows` |  |  | Removal rows. |
| `test_main_window.py` | `test_vita3k_is_set_up_once_installed` |  |  | Once Vita3K is installed, and while it does not run, the app turns its welcome window and its update check off in config.yml (owner, 03-11-2026); the Log tab says so once, and nothing is written while Vita3K runs. |
| `test_main_window.py` | `test_no_user_name_on_the_screen` |  |  | The user's folders show as Windows writes them for anyone (owner, 03-11-2026: the privacy rule): the game folder and Vita3K's storage on the game folder's step, the firmware folder behind its info symbol, a game's folder in the table, and a message with a path in it. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_firmware_and_games` |  |  | Installed with firmware and games. |
| `test_main_window.py` | `test_no_games_yet` |  |  | No games yet. |
| `test_main_window.py` | `test_another_build_written_over_the_one_installed` |  |  | Another build written over the one installed. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_install_needs_a_tar_that_reads_7z_and_vita3k_its_runtime` |  |  | Windows 10's tar cannot unpack Vita3K's archive: Install says so and asks nothing. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_the_firmware_is_taken_from_the_apps_folder` |  |  | The PUP files put in Games/Vita/Firmware are given to Vita3K by themselves, the largest first, one after the other, once Vita3K is installed (owner, 03-11-2026): each file once as it is, not while Vita3K runs. |
| `test_main_window.py` | `test_the_firmware_installed_through_vita3k` |  |  | --firmware: Vita3K installs the file and quits, without its window. |
| `test_main_window.py` | `test_a_package_installed_through_vita3k` |  |  | A package installed through vita3k. |
| `test_main_window.py` | `test_the_runs_without_a_window_end_in_time` |  |  | Vita3K without its window is waited for to its end, outside what the app set up for itself; one that does not end in time is ended. |
| `test_main_window.py` | `test_a_vpk_installed_in_vita3ks_window` |  |  | A vpk installed in vita3ks window. |
| `test_main_window.py` | `test_vita3ks_window` |  |  | Vita3K settings: Vita3K's own window, the build in use pointed at the app's Vita3K folder and without a game; off until Vita3K is installed. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | The managers' design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills under the header's, the tabs, in the suite's accent; Games Install opens the menu of what to install from. |
| `test_main_window.py` | `test_a_newer_vita3k_is_mentioned` |  |  | A newer vita3k is mentioned. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_blueprint_layout` |  |  | The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also its narrowest, and what is in it asks for no more; Play time in the second row; the five tabs share the whole width, the last one up to the margin, with no line over them; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_the_play_time_in_the_second_row` |  |  | Play time, in the second row (owner, 18-11-2026): all games together, as Vita3K counts it in its time.xml, each game's time in the tip under its title. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_the_screen_setting` |  |  | The Screen setting column (owner, 29-11-2026): the game's own file in Vita3K, config.yml's choice without one, the emulator part written alone with config.yml's values beside it, a file's other parts kept, and nothing while Vita3K runs. |
| `test_main_window.py` | `test_without_its_own_file_a_game_shows_config_yml_s_choice` |  |  | Without its own file a game shows config yml s choice. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | The Start game tab (owner, 29-11-2026, as BC-250 KytyPS5 Manager's): the chosen game started in the app's play mode, as Win Game Loader starts it, and the open tab stays open. |
| `test_main_window.py` | `test_the_controller_state_beside_the_title` |  |  | Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list, looked at again every few seconds (owner, 24-10-2026: a controller switched off by its idle timer left a game without one); a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_exit_vita3k_is_on_while_vita3k_runs_and_ends_it_at_once` |  |  | Exit Vita3K (owner, 22-11-2026): the first button beside Vita3K settings, on only while Vita3K runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what Vita3K printed (emulator.log beside it, which the play mode writes). |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_no_user_name_in_an_error_or_a_path` |  |  | A path the window shows has the user's folder as Windows writes it for anyone, never with the user's name. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running Vita3K left some and said it was removed. |
| `test_play_mode.py` | `test_play_starts_vita3k_with_the_game_and_its_folder` |  |  | Play starts vita3k with the game and its folder. |
| `test_play_mode.py` | `test_vita3k_that_cannot_start_is_an_error` |  |  | Vita3k that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, Vita3K's own log is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_record.py` | `test_the_game_is_read_from_vita3ks_arguments` |  |  | The game is read from vita3ks arguments. |
| `test_record.py` | `test_the_log_and_the_keys_of_a_run` |  |  | Vita3K writes its own log anew each time it starts: the emulator log copies in what this run writes. |
| `test_record.py` | `test_the_title_is_the_games_own_else_its_folders_name` |  |  | The title is the games own else its folders name. |
| `test_saves.py` | `test_the_saves_are_read_from_their_folders` |  |  | The saves are read from their folders. |
| `test_saves.py` | `test_export_and_import_again` |  |  | Export and import again. |
| `test_saves.py` | `test_what_is_no_save_is_refused` |  |  | What is no save is refused. |
| `test_saves.py` | `test_the_tab_lists_exports_imports_and_deletes` |  |  | The tab lists exports imports and deletes. |
| `test_saves.py` | `test_nothing_is_changed_while_vita3k_runs` |  |  | Nothing is changed while vita3k runs. |
| `test_saves.py` | `test_the_play_time_vita3k_counts` |  |  | The play time vita3k counts. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_folder_name_with_a_space_is_quoted` |  |  | Windows reads a command line by its double quotes: a homebrew's folder name may hold a space. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_userdata.py` | `test_vita3ks_folder_is_the_apps` |  |  | The app's Vita3K folder, which every build's portable junction points to. |
| `test_userdata.py` | `test_the_config_yml_of_build_4464` |  |  | The config yml of build 4464. |
| `test_userdata.py` | `test_the_storage_where_vita3k_keeps_it` |  |  | In its portable mode Vita3K keeps the storage in fs in its folder, and pref-path does not move it. |
| `test_userdata.py` | `test_the_firmware_parts` |  |  | The firmware parts. |
| `test_userdata.py` | `test_what_one_install_wrote` |  |  | What one install wrote. |
| `test_userdata.py` | `test_the_lines_the_app_owns_are_set_in_place` |  |  | The welcome window and the update check off (owner, 03-11-2026): the lines set where build 4464 wrote them, every other line kept; a second run changes nothing; a missing key goes before the end, a missing file is made. |
| `test_userdata.py` | `test_the_last_line_of_vita3ks_log` |  |  | What a run without Vita3K's window ended with: Vita3K.exe has no console, so its log tells. |
| `test_userdata.py` | `test_a_games_own_file_vita3k_could_not_read_is_left_alone` |  |  | Vita3K deletes a file of its own it cannot read; the app changes nothing in it and says so. |

## apps/vram

18 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_board.py` | `test_the_split_is_what_the_driver_has_rounded_up` |  |  | The split is what the driver has rounded up. |
| `test_board.py` | `test_a_reading` |  |  | A reading. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_opens` |  |  | The window opens. |
| `test_main_window.py` | `test_a_change_waits_for_the_restart_and_undo_puts_it_back` |  |  | A change waits for the restart and undo puts it back. |
| `test_main_window.py` | `test_a_request_that_waits_can_be_taken_away` |  |  | A request that waits can be taken away. |
| `test_main_window.py` | `test_a_restart_without_the_split_is_said` |  |  | A restart without the split is said. |
| `test_main_window.py` | `test_a_no_changes_nothing` |  |  | A no changes nothing. |
| `test_main_window.py` | `test_without_the_bootloader_the_split_only_shows` |  |  | Without the bootloader the split only shows. |
| `test_main_window.py` | `test_a_board_that_does_not_say_its_split` |  |  | A board that does not say its split. |
| `test_main_window.py` | `test_every_choice_is_a_split_the_program_writes` |  |  | Every choice is a split the program writes. |
| `test_request.py` | `test_the_request_is_one_file_with_the_split` |  |  | The request is one file with the split. |
| `test_request.py` | `test_a_split_the_board_does_not_have_is_refused` |  |  | A split the board does not have is refused. |
| `test_request.py` | `test_nothing_is_asked_when_the_program_did_not_run` |  |  | Nothing is asked when the program did not run. |
| `test_request.py` | `test_nothing_is_asked_of_a_program_that_does_not_know_the_file` |  |  | Nothing is asked of a program that does not know the file. |
| `test_request.py` | `test_a_partition_that_does_not_open_is_said` |  |  | A partition that does not open is said. |
| `test_request.py` | `test_the_elevated_copy_opens_no_window` |  |  | The elevated copy opens no window. |

## apps/webcam

108 tests in 11 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_from_the_plug_to_the_picture` |  |  | From the plug to the picture. |
| `test_app_log.py` | `test_what_fails` |  |  | What fails. |
| `test_camera.py` | `test_ids_are_read_from_the_instance` |  |  | Ids are read from the instance. |
| `test_camera.py` | `test_speed_text` |  |  | Speed text. |
| `test_camera.py` | `test_a_boot_loader_without_a_driver` |  |  | A boot loader without a driver. |
| `test_camera.py` | `test_a_boot_loader_with_winusb` |  |  | A boot loader with winusb. |
| `test_camera.py` | `test_the_ready_camera_with_its_webcam_name` |  |  | The ready camera with its webcam name. |
| `test_camera.py` | `test_a_ready_camera_comes_first` |  |  | A ready camera comes first. |
| `test_camera.py` | `test_a_ps4_camera_behind_sonys_adapter` |  |  | A ps4 camera behind sonys adapter. |
| `test_camera.py` | `test_a_slow_port` |  |  | A slow port. |
| `test_camera.py` | `test_other_devices_are_left_out` |  |  | Other devices are left out. |
| `test_controls.py` | `test_the_range_and_the_default_are_the_cameras_own` |  |  | The range and the default are the cameras own. |
| `test_controls.py` | `test_the_answers_of_the_real_camera` |  |  | The answers of the real camera. |
| `test_controls.py` | `test_an_answer_without_a_range_is_no_setting` |  |  | An answer without a range is no setting. |
| `test_controls.py` | `test_only_what_the_camera_has_is_read` |  |  | Only what the camera has is read. |
| `test_controls.py` | `test_a_press_stays_on_a_step_within_the_range` |  |  | A press stays on a step within the range. |
| `test_controls.py` | `test_the_words_of_a_value` |  |  | The words of a value. |
| `test_controls.py` | `test_the_values_are_set_and_read_back` |  |  | The values are set and read back. |
| `test_controls.py` | `test_a_value_the_camera_refuses_is_named` |  |  | A value the camera refuses is named. |
| `test_controls.py` | `test_without_a_wish_nothing_is_written` |  |  | Without a wish nothing is written. |
| `test_driver.py` | `test_only_the_boot_loader_is_bound` |  |  | Only the boot loader is bound. |
| `test_driver.py` | `test_the_elevated_copy_refuses_another_device` |  |  | The elevated copy refuses another device. |
| `test_driver.py` | `test_the_elevated_copy_reports_a_failure` |  |  | The elevated copy reports a failure. |
| `test_driver.py` | `test_the_elevated_command_from_the_checkout` |  |  | The elevated command from the checkout. |
| `test_driver.py` | `test_the_elevated_command_of_the_installed_program` |  |  | The elevated command of the installed program. |
| `test_driver.py` | `test_what_each_outcome_says` |  |  | What each outcome says. |
| `test_firmware.py` | `test_the_pinned_file_is_a_known_one` |  |  | The pinned file is a known one. |
| `test_firmware.py` | `test_download_stores_the_checked_file` |  |  | Download stores the checked file. |
| `test_firmware.py` | `test_download_refuses_another_file` |  |  | Download refuses another file. |
| `test_firmware.py` | `test_download_says_why_it_failed` |  |  | Download says why it failed. |
| `test_firmware.py` | `test_an_own_file_is_taken` |  |  | An own file is taken. |
| `test_firmware.py` | `test_what_cannot_be_the_firmware_is_refused` |  |  | What cannot be the firmware is refused. |
| `test_firmware.py` | `test_a_ps4_cameras_firmware_is_refused` |  |  | A ps4 cameras firmware is refused. |
| `test_firmware.py` | `test_a_missing_file_says_so` |  |  | A missing file says so. |
| `test_firmware.py` | `test_the_folder_is_the_suites` |  |  | The folder is the suites. |
| `test_loader.py` | `test_chunks_carry_their_offset` |  |  | Chunks carry their offset. |
| `test_loader.py` | `test_upload_sends_every_chunk_then_the_start` |  |  | Upload sends every chunk then the start. |
| `test_loader.py` | `test_a_start_left_unanswered_is_fine` |  |  | A start left unanswered is fine. |
| `test_loader.py` | `test_a_short_transfer_stops_the_upload` |  |  | A short transfer stops the upload. |
| `test_loader.py` | `test_an_empty_file_is_refused` |  |  | An empty file is refused. |
| `test_loader.py` | `test_bandwidth_patch` |  |  | Bandwidth patch. |
| `test_loader.py` | `test_bursts_default_to_full` |  |  | Bursts default to full. |
| `test_loader.py` | `test_load_waits_for_the_webcam` |  |  | Load waits for the webcam. |
| `test_loader.py` | `test_load_takes_a_camera_that_came_back_on_the_other_hub` |  |  | A USB 3 socket is a port on a USB 2 hub and one on a USB 3 hub: a camera not ready before counts. |
| `test_loader.py` | `test_load_says_when_the_camera_does_not_come_back` |  |  | Load says when the camera does not come back. |
| `test_loader.py` | `test_load_says_when_the_camera_cannot_be_opened` |  |  | Load says when the camera cannot be opened. |
| `test_main_window.py` | `test_version_is_the_single_source` |  |  | Version is the single source. |
| `test_main_window.py` | `test_icons_are_beside_the_package` |  |  | Icons are beside the package. |
| `test_main_window.py` | `test_the_window_and_its_pages` |  |  | The window and its pages. |
| `test_main_window.py` | `test_the_camera_page_says_what_to_do_next` |  |  | The camera page says what to do next. |
| `test_main_window.py` | `test_a_size_with_several_rates_has_them_in_a_menu_of_its_own` |  |  | A size with several rates has them in a menu of its own. |
| `test_main_window.py` | `test_it_looks_less_often_while_another_window_has_the_focus` |  |  | It looks less often while another window has the focus. |
| `test_main_window.py` | `test_arrow_keys_on_the_full_screen` |  |  | Arrow keys on the full screen. |
| `test_main_window.py` | `test_nothing_is_drawn_behind_the_full_screen` |  |  | Nothing is drawn behind the full screen. |
| `test_main_window.py` | `test_no_camera` |  |  | No camera. |
| `test_main_window.py` | `test_allow_access_is_offered_only_while_the_boot_loader_has_no_driver` |  |  | Allow access is offered only while the boot loader has no driver. |
| `test_main_window.py` | `test_allow_access_declined` |  |  | Allow access declined. |
| `test_main_window.py` | `test_a_slow_port_is_flagged` |  |  | A slow port is flagged. |
| `test_main_window.py` | `test_a_ps4_camera_is_found_but_not_loaded` |  |  | A ps4 camera is found but not loaded. |
| `test_main_window.py` | `test_load_firmware_by_hand` |  |  | Load firmware by hand. |
| `test_main_window.py` | `test_the_bandwidth_setting_goes_with_the_load` |  |  | The bandwidth setting goes with the load. |
| `test_main_window.py` | `test_a_failed_load_by_hand_is_shown` |  |  | A failed load by hand is shown. |
| `test_main_window.py` | `test_loads_by_itself_once_per_plug_in` |  |  | Loads by itself once per plug in. |
| `test_main_window.py` | `test_not_by_itself_when_switched_off` |  |  | Not by itself when switched off. |
| `test_main_window.py` | `test_not_by_itself_without_firmware` |  |  | Not by itself without firmware. |
| `test_main_window.py` | `test_the_exposure_is_kept_while_a_webcam_is_there` |  |  | The exposure is kept while a webcam is there. |
| `test_main_window.py` | `test_an_exposure_that_could_not_be_set_is_shown_and_tried_again_on_refresh` |  |  | An exposure that could not be set is shown and tried again on refresh. |
| `test_main_window.py` | `test_download` |  |  | Download. |
| `test_main_window.py` | `test_download_failure_is_shown` |  |  | Download failure is shown. |
| `test_main_window.py` | `test_use_a_file` |  |  | Use a file. |
| `test_main_window.py` | `test_ready_camera_and_its_preview` |  |  | Ready camera and its preview. |
| `test_main_window.py` | `test_views_of_a_stereo_frame` |  |  | Views of a stereo frame. |
| `test_main_window.py` | `test_unplugging_stops_the_preview` |  |  | Unplugging stops the preview. |
| `test_main_window.py` | `test_a_preview_that_does_not_start_or_fails_is_shown` |  |  | A preview that does not start or fails is shown. |
| `test_main_window.py` | `test_full_screen_shows_the_picture_and_starts_the_preview` |  |  | Full screen shows the picture and starts the preview. |
| `test_main_window.py` | `test_full_screen_zoom_pan_and_gray` |  |  | Full screen zoom pan and gray. |
| `test_main_window.py` | `test_full_screen_screenshot_and_recording` |  |  | Full screen screenshot and recording. |
| `test_main_window.py` | `test_full_screen_mode_steps` |  |  | Full screen mode steps. |
| `test_main_window.py` | `test_closing_the_window_ends_a_recording` |  |  | Closing the window ends a recording. |
| `test_main_window.py` | `test_picture_settings_stand_beside_the_picture` |  |  | Picture settings stand beside the picture. |
| `test_main_window.py` | `test_without_a_ready_camera_there_are_no_picture_settings` |  |  | Without a ready camera there are no picture settings. |
| `test_main_window.py` | `test_a_press_sets_the_camera_and_is_kept` |  |  | A press sets the camera and is kept. |
| `test_main_window.py` | `test_the_value_and_defaults_go_back_to_the_cameras_own` |  |  | The value and defaults go back to the cameras own. |
| `test_main_window.py` | `test_a_camera_plugged_in_again_gets_the_users_settings` |  |  | A camera plugged in again gets the users settings. |
| `test_main_window.py` | `test_a_setting_the_camera_refuses_is_told_and_not_kept` |  |  | A setting the camera refuses is told and not kept. |
| `test_main_window.py` | `test_settings_that_are_not_readable_count_as_none` |  |  | Settings that are not readable count as none. |
| `test_main_window.py` | `test_every_button_beside_the_picture_fits` |  |  | Every button beside the picture fits. |
| `test_modes.py` | `test_one_camera_or_both` |  |  | One camera or both. |
| `test_modes.py` | `test_order_and_default` |  |  | Order and default. |
| `test_modes.py` | `test_chosen_falls_back_to_the_default` |  |  | Chosen falls back to the default. |
| `test_modes.py` | `test_crop` |  |  | Crop. |
| `test_picture.py` | `test_auto_exposure_is_set_and_read_back` |  |  | Auto exposure is set and read back. |
| `test_picture.py` | `test_a_camera_that_is_waking_is_asked_again` |  |  | It may answer with its old mode while it wakes (the owner's Ally X, 01-11-2026). |
| `test_picture.py` | `test_a_camera_that_keeps_its_exposure_is_let_go` |  |  | A camera that keeps its exposure is let go. |
| `test_picture.py` | `test_the_request_is_the_size_the_driver_expects` |  |  | KSPROPERTY_CAMERACONTROL_S is 40 bytes on 64-bit Windows: 36 gave ERROR_INSUFFICIENT_BUFFER. |
| `test_picture.py` | `test_a_property_is_asked_by_its_set_and_number` |  |  | A property is asked by its set and number. |
| `test_picture.py` | `test_a_closed_driver_is_not_asked` |  |  | A closed driver is not asked. |
| `test_preview.py` | `test_the_zoom_steps_and_stops_at_its_ends` |  |  | The zoom steps and stops at its ends. |
| `test_preview.py` | `test_the_zoomed_part_moves_within_the_picture` |  |  | The zoomed part moves within the picture. |
| `test_preview.py` | `test_the_area_that_shows` |  |  | The area that shows. |
| `test_preview.py` | `test_shown_cuts_and_grays` |  |  | Shown cuts and grays. |
| `test_preview.py` | `test_a_drag_is_a_part_of_the_picture_drawn` |  |  | A drag is a part of the picture drawn. |
| `test_preview.py` | `test_a_camera_that_stops_sending_is_told` |  |  | Not only a mode without a first frame: each frame drawn starts the wait again. |
| `test_record.py` | `test_a_new_file_is_named_after_the_app_and_the_time` |  |  | A new file is named after the app and the time. |
| `test_record.py` | `test_the_folders_are_the_users_pictures_and_videos` |  |  | The folders are the users pictures and videos. |
| `test_record.py` | `test_a_screenshot_is_a_png_in_a_new_folder` |  |  | A screenshot is a png in a new folder. |
| `test_record.py` | `test_a_screenshot_that_cannot_be_written_says_so` |  |  | A screenshot that cannot be written says so. |
| `test_record.py` | `test_a_recording_is_written_and_reads_back` |  |  | A recording is written and reads back. |

## apps/xenia

84 tests in 9 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_app_log.py` | `test_what_was_started_and_what_came_of_it` |  |  | What was started and what came of it. |
| `test_app_log.py` | `test_a_change_and_an_error` |  |  | A change and an error. |
| `test_app_log.py` | `test_the_window_shows_the_line_the_file_has` |  |  | The window shows the line the file has. |
| `test_app_log.py` | `test_controllers_that_cannot_be_read_are_told_once` |  |  | Controllers that cannot be read are told once. |
| `test_emulator.py` | `test_the_pin_points_at_the_release` |  |  | The addresses follow the pinned build, whichever it is: moving the pin changes no test. |
| `test_emulator.py` | `test_install_and_remove` |  |  | Install and remove. |
| `test_emulator.py` | `test_an_older_version_stays_beside_it` |  |  | An older version stays beside it. |
| `test_emulator.py` | `test_a_different_file_is_refused` |  |  | A different file is refused. |
| `test_emulator.py` | `test_a_failed_install_keeps_the_installed_one` |  |  | A failed install keeps the installed one. |
| `test_emulator.py` | `test_the_pinned_build_back_in_use_without_a_download` |  |  | The pinned build back in use without a download. |
| `test_emulator.py` | `test_xenias_command_names_the_build_in_use_and_the_shared_storage` |  |  | Xenia on Windows keeps its settings and saves beside its program: --storage_root gives every build one folder, the app's own. |
| `test_emulator.py` | `test_the_runtime_xenia_needs` |  |  | The runtime xenia needs. |
| `test_emulator.py` | `test_download_errors_say_what_happened` |  |  | Download errors say what happened. |
| `test_emulator.py` | `test_a_newer_xenia` |  |  | A newer xenia. |
| `test_emulator.py` | `test_xenia_running_and_its_end` |  |  | Xenia running and its end. |
| `test_emulator.py` | `test_the_builds_on_github` |  |  | The version manager's list: the Windows archive of each Canary build, with GitHub's SHA-256. |
| `test_games.py` | `test_a_disc_image_at_each_place` |  |  | A disc image at each place. |
| `test_games.py` | `test_what_is_no_xbox_360_disc_is_not_a_game` |  |  | What is no xbox 360 disc is not a game. |
| `test_games.py` | `test_the_title_id_of_an_xex` |  |  | The title id of an xex. |
| `test_games.py` | `test_an_unpacked_disc_is_its_default_xex` |  |  | An unpacked disc is its default xex. |
| `test_games.py` | `test_a_zar_is_listed_under_its_name` |  |  | A zar is listed under its name. |
| `test_games.py` | `test_games_on_demand_and_arcade_packages` |  |  | Games on demand and arcade packages. |
| `test_games.py` | `test_other_packages_are_no_games` |  |  | Other packages are no games. |
| `test_games.py` | `test_a_package_without_a_name_is_named_after_its_file` |  |  | A package without a name is named after its file. |
| `test_games.py` | `test_the_scan_sorts_finds_once_and_stops_at_a_depth` |  |  | The scan sorts finds once and stops at a depth. |
| `test_games.py` | `test_a_linked_game_is_counted_once` |  |  | A linked game is counted once. |
| `test_games.py` | `test_a_failing_card_ends_no_scan` |  |  | A failing card ends no scan. |
| `test_library.py` | `test_fixed_folders` |  |  | Fixed folders. |
| `test_library.py` | `test_removal_rows` |  |  | Removal rows. |
| `test_main_window.py` | `test_before_installing` |  |  | Before installing. |
| `test_main_window.py` | `test_installed_with_games` |  |  | Installed with games. |
| `test_main_window.py` | `test_an_older_build_is_offered_the_pinned_one` |  |  | An older build is offered the pinned one. |
| `test_main_window.py` | `test_the_apps_own_game_folders` |  |  | The games are put in Games/XBOX360 in the home folder, made when the app opens, and in Games/XBOX360 on a removable drive that has one (owner, 03-11-2026: fixed folders, no folder choosing); no folder is chosen or remembered any more. |
| `test_main_window.py` | `test_install_runs_off_the_window` |  |  | Install runs off the window. |
| `test_main_window.py` | `test_an_unexpected_error_frees_the_window` |  |  | A job that raises what it does not catch: the window says so and is free again; the app's log has it. |
| `test_main_window.py` | `test_a_failed_install_says_so` |  |  | A failed install says so. |
| `test_main_window.py` | `test_remove` |  |  | Remove. |
| `test_main_window.py` | `test_install_needs_a_tar_that_reads_7z_and_xenia_its_runtime` |  |  | Windows 10's tar cannot unpack Xenia's archive: Install says so and asks nothing. |
| `test_main_window.py` | `test_xenias_window` |  |  | Xenia settings opens Xenia's own window: the build in use with the app's storage folder, without a game. |
| `test_main_window.py` | `test_the_look_in_the_suites_accent` |  |  | BC-250 RPCS3 Manager's design (owner, 07-11-2026): the Refresh pill and the boxes in the header, the action pills under the header's, a third of the width each, the tabs. |
| `test_main_window.py` | `test_a_newer_build_is_mentioned` |  |  | A newer build is mentioned. |
| `test_main_window.py` | `test_the_log_tab` |  |  | What the window says goes to the Log tab with the time, after what the log file held already. |
| `test_main_window.py` | `test_clear_logs_empties_the_log` |  |  | Clear logs, the tab beside Log that is a button (owner, 18-11-2026): the log file emptied, the older ones beside it removed and the Log tab emptied with them, the open page kept. |
| `test_main_window.py` | `test_the_blueprint_layout` |  |  | The managers' design (owner, 18-11-2026, BC-250 PPSSPP Manager's): the window 900 wide when it opens, which is also its narrowest, and what is in it asks for no more (no Play time: Xenia counts none); the five tabs share the whole width, the last one up to the margin, with no line over them; under the header's pills the two links alone, in the type of a pill's caption, each still a link. |
| `test_main_window.py` | `test_remove_game_asks_what_to_keep` |  |  | Games Uninstall (Remove game… until 20-11-2026; owner, 03-11-2026): the keep window lists what would go; Cancel deletes nothing, Delete marked deletes the rows still ticked off the window's thread and says what went and what stayed. |
| `test_main_window.py` | `test_more_settings` |  |  | More settings (owner, 29-11-2026: the Settings tab became a button beside Xenia settings) opens the settings Xenia's own window does not have, in core's SettingsDialog: Xenia's defaults while there is no file, a change written into Xenia's own folder at once, and nothing while Xenia runs. |
| `test_main_window.py` | `test_each_games_screen` |  |  | The Screen setting column (owner, 29-11-2026): Keep the shape or Fill screen, in the game's own file in Xenia (config/<title ID>.config.toml); Xenia's own file's value for a game without one; off for a game whose title ID the app cannot read; nothing written while Xenia runs. |
| `test_main_window.py` | `test_start_game_starts_the_chosen_game_directly` |  |  | Start game (owner, 29-11-2026, as BC-250 KytyPS5 Manager's) runs the app's play mode, as Win Game Loader does, and waits until Xenia runs. |
| `test_main_window.py` | `test_the_controller_state_beside_the_title` |  |  | Controller connected or No controller (owner, 18-11-2026: as the other managers show it), from SDL's list of controllers, looked at again every few seconds; a reader that cannot read them is said too. |
| `test_main_window.py` | `test_the_controller_reader_asks_sdl` |  |  | The controller reader asks sdl. |
| `test_main_window.py` | `test_the_version_pill` |  |  | The version is a pill (owner, 20-11-2026, as shadPS4's own launcher): its menu lists the builds installed and puts another in use; Manage versions… opens the version manager (core's BuildsDialog) on the same folder. |
| `test_main_window.py` | `test_exit_xenia_is_on_while_xenia_runs_and_ends_it_at_once` |  |  | Exit Xenia (owner, 22-11-2026): the first button beside Xenia settings, on only while Xenia runs; a click ends it with no question and the line under the tabs says so. |
| `test_main_window.py` | `test_xenia_processes_are_found_and_ended_with_what_they_started` |  |  | The matcher finds Xenia's process; end() ends what it started first, then Xenia. |
| `test_main_window.py` | `test_view_logs_shows_the_emulators_log_too` |  |  | View logs (owner, 26-11-2026): two radio buttons above the log choose the app's log or what Xenia printed (emulator.log beside it, which the play mode writes with Xenia's own log copied in: core's gamelog). |
| `test_main_window.py` | `test_clean_up_takes_every_shortcut_of_the_app_out_of_steam` |  |  | Steam Clean up (owner, 26-12-2026: Win Game Loader starts the games): there only while Steam has shortcuts this app made. |
| `test_main_window.py` | `test_clean_up_says_why_steam_was_not_changed` |  |  | Clean up says why steam was not changed. |
| `test_main_window.py` | `test_without_steam_there_is_nothing_to_clean_up` |  |  | Without steam there is nothing to clean up. |
| `test_main_window.py` | `test_games_uninstall_takes_the_old_shortcut_too` |  |  | Games uninstall takes the old shortcut too. |
| `test_main_window.py` | `test_a_window_without_a_controller_says_so_on_the_desktop_once` |  |  | Opened without a controller, the window sends one desktop notification (owner, 28-11-2026); a controller gone later, a window opened with one, or controllers that cannot be read, sends none. |
| `test_main_window.py` | `test_what_the_window_says_shows_no_user_name` |  |  | A path in the line under the tabs has the user's folder as Windows writes it for anyone. |
| `test_main_window.py` | `test_uninstall_waits_until_the_emulator_is_closed` |  |  | Windows keeps files that are in use, so a removal beside a running Xenia left some and said it was removed. |
| `test_play_mode.py` | `test_play_starts_xenia_with_the_game` |  |  | Play starts xenia with the game. |
| `test_play_mode.py` | `test_a_game_that_is_gone_starts_nothing` |  |  | A game that is gone starts nothing. |
| `test_play_mode.py` | `test_xenia_that_cannot_start_is_an_error` |  |  | Xenia that cannot start is an error. |
| `test_play_mode.py` | `test_the_emulator_log_and_the_recording_keys_go_with_the_game` |  |  | While the game runs, Xenia's own log (xenia.log, --log_file) is copied into the emulator log beside the app's log (core's gamelog, View logs shows it), and Alt+F8 to Alt+F11 record the game, named after its title (core's recorder; record.py). |
| `test_play_mode.py` | `test_the_log_names_the_game_that_starts` |  |  | The app's log has the game's title before the game starts (View logs shows it). |
| `test_saves.py` | `test_the_saves_are_read_from_their_folders` |  |  | The saves are read from their folders. |
| `test_saves.py` | `test_export_and_import_again_with_the_headers` |  |  | Export and import again with the headers. |
| `test_saves.py` | `test_what_is_no_save_or_has_no_profile_is_refused` |  |  | What is no save or has no profile is refused. |
| `test_saves.py` | `test_delete_takes_the_header_too` |  |  | Delete takes the header too. |
| `test_saves.py` | `test_the_tab_lists_exports_imports_and_deletes` |  |  | The tab lists exports imports and deletes. |
| `test_saves.py` | `test_no_profile_yet_and_nothing_changed_while_xenia_runs` |  |  | No profile yet and nothing changed while xenia runs. |
| `test_shortcuts.py` | `test_the_launch_line` |  |  | The launch line. |
| `test_shortcuts.py` | `test_whose_shortcut_it_is` |  |  | Whose shortcut it is. |
| `test_shortcuts.py` | `test_a_shortcut_from_the_checkout_is_the_apps_too` |  |  | A shortcut from the checkout is the apps too. |
| `test_shortcuts.py` | `test_taken_out_with_their_artwork_beside_other_shortcuts` |  |  | Taken out with their artwork beside other shortcuts. |
| `test_xenia_settings.py` | `test_the_defaults_without_a_file` |  |  | The defaults without a file. |
| `test_xenia_settings.py` | `test_a_value_written_in_xenias_layout` |  |  | A value written in xenias layout. |
| `test_xenia_settings.py` | `test_a_key_or_a_section_the_file_lacks` |  |  | A key or a section the file lacks. |
| `test_xenia_settings.py` | `test_every_setting_is_one_of_xenias` |  |  | The sections and defaults as build e6cd2e4 defines them; a CHOICE's default is one of its choices; the choices the Windows build has. |
| `test_xenia_settings.py` | `test_the_forms_of_a_value` |  |  | The forms of a value. |
| `test_xenia_settings.py` | `test_only_what_xenias_own_window_lacks` |  |  | Anti-aliasing and scaling went (owner, 29-11-2026): Xenia's post-processing window (F6) sets them. |
| `test_xenia_settings.py` | `test_a_games_screen_setting_in_its_own_file` |  |  | <Xenia's folder>/config/<title ID>.config.toml, the ID in capitals (build 078898c's LoadGameConfig); the other lines kept, Xenia's own file left alone. |
| `test_xenia_settings.py` | `test_a_game_without_its_own_file_shows_xenias_value` |  |  | A game without its own file shows xenias value. |

## core

518 tests in 56 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_action_tab.py` | `test_it_is_the_last_tab_with_its_name_and_tooltip` |  |  | It is the last tab with its name and tooltip. |
| `test_action_tab.py` | `test_a_click_acts_and_the_open_page_stays` |  |  | A click acts and the open page stays. |
| `test_action_tab.py` | `test_the_keyboard_passes_it_by` |  |  | The keyboard passes it by. |
| `test_action_tab.py` | `test_a_press_beside_the_tabs_does_nothing` |  |  | A press beside the tabs does nothing. |
| `test_action_tab.py` | `test_two_action_tabs_in_one_row` |  |  | Clear logs beside Start game (owner, 18-11-2026): each acts on its own click, and neither sends the tabs to the other. |
| `test_app_help.py` | `test_create_app_sets_names_and_current` |  |  | Create app sets names and current. |
| `test_app_help.py` | `test_org_only_when_declared` |  |  | Org only when declared. |
| `test_app_help.py` | `test_help_view` |  |  | Help view. |
| `test_app_settings.py` | `test_a_bare_qsettings_is_an_ini_file_on_windows` |  |  | Workspace rule 36: on Windows an app with .ini settings keeps a bare QSettings() out of the registry. |
| `test_appinfo.py` | `test_defaults` |  |  | Defaults. |
| `test_appinfo.py` | `test_existing_settings_names_are_kept` |  |  | Existing settings names are kept. |
| `test_applog.py` | `test_the_file_is_in_the_suites_folder` |  |  | The file is in the suites folder. |
| `test_applog.py` | `test_the_file_and_its_lines` |  |  | The file and its lines. |
| `test_applog.py` | `test_an_uncaught_error_is_logged` |  |  | An uncaught error is logged. |
| `test_applog.py` | `test_without_a_folder_the_log_goes_to_stderr` |  |  | Without a folder the log goes to stderr. |
| `test_applog.py` | `test_a_private_log_masks_the_users_folders` |  |  | private=True (owner, 29-10-2026): no user name in a line. |
| `test_applog.py` | `test_clear_empties_the_log_and_the_older_ones` |  |  | Clear logs (owner, 18-11-2026): the file emptied while it stays the app's log, the older ones removed. |
| `test_applog.py` | `test_a_threads_error_and_one_in_a_del_are_logged` |  |  | A threads error and one in a del are logged. |
| `test_applog.py` | `test_the_same_error_is_written_once_with_a_count` |  |  | The same error is written once with a count. |
| `test_applog.py` | `test_a_full_file_that_another_program_has_open_keeps_its_lines` |  |  | A game's own process and the window write one log. |
| `test_applog.py` | `test_the_log_begins_and_ends_with_the_app` |  |  | The log begins and ends with the app. |
| `test_applog.py` | `test_a_closed_log_leaves_no_open_file` |  |  | A tool opens the portal in a temp folder: Windows does not delete that folder while a file in it is open. |
| `test_applog.py` | `test_the_kinds` |  |  | The kinds. |
| `test_applog.py` | `test_a_line_for_a_window_is_the_line_in_the_file` |  |  | A line for a window is the line in the file. |
| `test_applog.py` | `test_without_an_app_nothing_is_written` |  |  | Without an app nothing is written. |
| `test_applog.py` | `test_a_message_that_counts_or_comes_at_every_look_is_written_once` |  |  | A message that counts or comes at every look is written once. |
| `test_applog.py` | `test_what_fails_at_every_look_is_written_once` |  |  | What fails at every look is written once. |
| `test_applog.py` | `test_an_app_with_private_messages_keeps_them_out` |  |  | An app with private messages keeps them out. |
| `test_applog.py` | `test_a_window_and_its_questions_are_in_the_log` |  |  | A window and its questions are in the log. |
| `test_applog.py` | `test_a_run_as_administrator_is_in_the_log` |  |  | A run as administrator is in the log. |
| `test_applog.py` | `test_a_name_comes_from_the_apps_info` |  |  | A name comes from the apps info. |
| `test_batteries.py` | `test_the_query_answers_in_its_form` |  |  | This machine's devices with a battery, as Windows lists them: a level from 0 to 100 each. |
| `test_before.py` | `test_before_a_game` |  |  | Before a game. |
| `test_before.py` | `test_the_first_button_is_colored_while_a_checked_row_needs_an_administrator` |  |  | The first button is colored while a checked row needs an administrator. |
| `test_before.py` | `test_before_a_benchmark_every_row_says_what_happens` |  |  | Before a benchmark every row says what happens. |
| `test_before.py` | `test_many_rows_scroll_and_the_one_with_the_focus_is_in_sight` |  |  | Many rows scroll and the one with the focus is in sight. |
| `test_before.py` | `test_no_button_is_too_narrow_for_its_words` |  |  | No button is too narrow for its words. |
| `test_before.py` | `test_what_is_closed_and_what_is_still_open` |  |  | Steam gets its own command. |
| `test_before.py` | `test_what_follows_the_closing_waits_for_it` |  |  | The apps' call with a window goes to close_then(). |
| `test_builds.py` | `test_builds_side_by_side` |  |  | Builds side by side. |
| `test_builds.py` | `test_a_build_older_than_build_json` |  |  | A folder an earlier version of a manager installed, without build.json: a build all the same. |
| `test_builds.py` | `test_a_different_file_changes_nothing` |  |  | A different file changes nothing. |
| `test_builds.py` | `test_download_errors` |  |  | Download errors. |
| `test_builds.py` | `test_a_zip_unpacked` |  |  | A zip unpacked. |
| `test_builds.py` | `test_an_archive_without_the_program_changes_nothing` |  |  | An archive without the program changes nothing. |
| `test_builds.py` | `test_current_names_only_a_build_that_is_there` |  |  | A "current" that names a folder that is gone, or anything but a folder's name, is no build in use. |
| `test_builds.py` | `test_replaced_by_its_own_size` |  |  | Replaced by its own size. |
| `test_builds.py` | `test_a_custom_build` |  |  | A custom build. |
| `test_builds.py` | `test_the_list_from_github` |  |  | The list from github. |
| `test_builds.py` | `test_the_latest_release_and_merging` |  |  | The latest release and merging. |
| `test_builds.py` | `test_the_version_pill_menu` |  |  | The version pill menu. |
| `test_builds.py` | `test_the_version_manager` |  |  | The version manager. |
| `test_builds.py` | `test_the_version_manager_asks_in_the_windows_look` |  |  | *confirm* asks before a delete and a download, in place of the message box. |
| `test_builds.py` | `test_the_version_manager_says_what_went_wrong` |  |  | The version manager says what went wrong. |
| `test_builds.py` | `test_the_version_manager_after_an_unexpected_error` |  |  | The version manager after an unexpected error. |
| `test_builds.py` | `test_a_custom_build_in_the_version_manager` |  |  | A custom build in the version manager. |
| `test_builds.py` | `test_tar_unpacks_into_the_folder` |  |  | Tar unpacks into the folder. |
| `test_builds.py` | `test_tar_refuses_a_file_outside_the_folder` |  |  | Tar refuses a file outside the folder. |
| `test_builds.py` | `test_tar_says_what_went_wrong` |  |  | Tar says what went wrong. |
| `test_builds.py` | `test_tar_is_asked_whether_it_reads_7z` |  |  | Tar is asked whether it reads 7z. |
| `test_card.py` | `test_card_has_the_symbols_in_the_title_row_and_no_pill_there` |  |  | Card has the symbols in the title row and no pill there. |
| `test_card.py` | `test_card_rows_hold_five_even_places_and_give_the_width` |  |  | Card rows hold five even places and give the width. |
| `test_card.py` | `test_card_takes_a_symbol_for_its_state` |  |  | A card whose state is a symbol has no words beside its name (owner, 08-12-2026). |
| `test_colored.py` | `test_a_colored_button_has_the_accent_only_while_it_can_do_something` |  |  | A colored button has the accent only while it can do something. |
| `test_colored.py` | `test_a_colored_symbol_too` |  |  | A colored symbol too. |
| `test_console.py` | `test_the_terminal_hides_and_comes_back` |  |  | The terminal hides and comes back. |
| `test_console.py` | `test_a_console_window_of_its_own_hides_too` |  |  | A console window of its own hides too. |
| `test_console.py` | `test_nothing_happens_without_a_terminal_on_screen` |  |  | Nothing happens without a terminal on screen. |
| `test_drift.py` | `test_only_once_shown_and_in_gunmetal_alone` |  |  | Nothing until the pill turns them on, and nothing in another theme. |
| `test_drift.py` | `test_they_come_in_different_sizes` |  |  | A picture for each size, each wider than the one before; the view shows several of them. |
| `test_drift.py` | `test_they_drift_without_a_controller` |  |  | Without a motion sensor each goes its own slow way. |
| `test_drift.py` | `test_they_follow_the_controller` |  |  | Turned right or left, tilted up or down: they all go the same way, a big one further than a small one. |
| `test_drift.py` | `test_a_roll_turns_them_around_the_middle` |  |  | Rolled counterclockwise: those right of the middle go up, those left of it go down. |
| `test_drift.py` | `test_the_push_fades_and_they_stay_on_the_view` |  |  | They glide on after the turn, slower and slower; one that leaves comes back at the other side. |
| `test_drift.py` | `test_a_game_stops_them` |  |  | Frames, and questions to the motion sensor, only while the window has the focus, as the falling ones. |
| `test_driver_logs.py` | `test_the_time_left` |  |  | The time left. |
| `test_driver_logs.py` | `test_the_folder_comes_before_the_setting` |  |  | The folder comes before the setting. |
| `test_driver_logs.py` | `test_off_removes_the_setting_and_leaves_the_folder` |  |  | Off removes the setting and leaves the folder. |
| `test_driver_logs.py` | `test_only_the_apps_own_times` |  |  | Only the apps own times. |
| `test_driver_logs.py` | `test_a_failure_turns_nothing_on` |  |  | A failure turns nothing on. |
| `test_driver_logs.py` | `test_logs_are_counted_and_never_deleted` |  |  | Logs are counted and never deleted. |
| `test_driver_logs.py` | `test_the_folders_access_rules` |  |  | The folders access rules. |
| `test_driver_logs.py` | `test_a_link_in_the_path_is_refused` |  |  | A link in the path is refused. |
| `test_drives.py` | `test_removable_drives_are_the_letters_windows_names_removable` |  |  | A fixed disk (3), a network drive (4) and an optical drive (5) are not; nothing off Windows. |
| `test_drives.py` | `test_game_folders_are_made_and_found` |  |  | Game folders are made and found. |
| `test_dualsense.py` | `test_find_gives_the_sony_gamepads_usb_first` |  |  | Find gives the sony gamepads usb first. |
| `test_dualsense.py` | `test_ps_and_create_on_usb_and_bluetooth` |  |  | Ps and create on usb and bluetooth. |
| `test_dualsense.py` | `test_a_rumble_on_usb_and_bluetooth` |  |  | A rumble on usb and bluetooth. |
| `test_dualsense.py` | `test_latest_drops_what_waited` |  |  | Latest drops what waited. |
| `test_elevated.py` | `test_the_command_finds_the_package_and_core` |  |  | The command finds the package and core. |
| `test_elevated.py` | `test_it_tells_the_exit_code` |  |  | It tells the exit code. |
| `test_elevated.py` | `test_a_no_and_a_failure_are_told_apart` |  |  | A no and a failure are told apart. |
| `test_exit_keys.py` | `test_escape_closes_the_window_from_the_widget_with_the_focus` |  |  | Escape closes the window from the widget with the focus. |
| `test_exit_keys.py` | `test_another_key_and_escape_with_a_modifier_do_nothing` |  |  | Another key and escape with a modifier do nothing. |
| `test_exit_keys.py` | `test_the_windows_own_escape_comes_first` |  |  | The windows own escape comes first. |
| `test_exit_keys.py` | `test_a_window_that_refuses_to_close_stays` |  |  | A window that refuses to close stays. |
| `test_exit_keys.py` | `test_a_dialog_a_menu_and_a_window_that_keeps_its_keys_are_left_alone` |  |  | A dialog a menu and a window that keeps its keys are left alone. |
| `test_exit_keys.py` | `test_a_dialog_keeps_qts_escape` |  |  | A dialog keeps qts escape. |
| `test_exit_keys.py` | `test_b_is_escape_for_the_app_with_the_focus` |  |  | B is escape for the app with the focus. |
| `test_exit_keys.py` | `test_b_without_the_focus_is_read_and_dropped` |  |  | B without the focus is read and dropped. |
| `test_exit_keys.py` | `test_b_right_after_the_focus_came_is_the_press_that_closed_another_app` |  |  | B right after the focus came is the press that closed another app. |
| `test_exit_keys.py` | `test_b_closes_a_dialog_before_the_window` |  |  | B closes a dialog before the window. |
| `test_exit_keys.py` | `test_without_a_controller_reader_there_is_escape_alone` |  |  | Without a controller reader there is escape alone. |
| `test_exit_keys.py` | `test_a_reader_that_fails_is_stopped_and_the_app_goes_on` |  |  | A reader that fails is stopped and the app goes on. |
| `test_exit_keys.py` | `test_stop_closes_the_reader` |  |  | Stop closes the reader. |
| `test_exit_keys.py` | `test_sdls_variables_do_not_stay_in_the_environment` |  |  | What the app starts later (Steam, an emulator) must not inherit SDL's dummy video driver; a value that was there before (from the portal that started the app) stays as it was. |
| `test_exit_keys.py` | `test_sdl_starts_without_the_two_readers_that_keep_the_processor_busy` |  |  | RAWINPUT and WGI took 12% of a core in every app with a controller (the owner's board, 20-12-2026). |
| `test_exit_keys.py` | `test_install_gives_the_app_its_exit_keys` |  |  | Install gives the app its exit keys. |
| `test_exit_keys.py` | `test_the_dpad_moves_the_focus_to_the_nearest_control` |  |  | The dpad moves the focus to the nearest control. |
| `test_exit_keys.py` | `test_a_held_direction_repeats_and_the_stick_moves_too` |  |  | A held direction repeats and the stick moves too. |
| `test_exit_keys.py` | `test_in_a_list_the_dpad_goes_through_the_rows_then_leaves_it` |  |  | In a list the dpad goes through the rows then leaves it. |
| `test_exit_keys.py` | `test_a_presses_a_button_and_checks_a_box` |  |  | A presses a button and checks a box. |
| `test_exit_keys.py` | `test_lb_and_rb_change_the_tab_and_pass_over_a_tab_that_acts` |  |  | Lb and rb change the tab and pass over a tab that acts. |
| `test_exit_keys.py` | `test_lb_and_rb_step_through_pages_that_are_pills` |  |  | A window without tabs opens its own pages (full/pages.py). |
| `test_exit_keys.py` | `test_the_touchpad_moves_the_pointer_and_clicks` |  |  | The touchpad moves the pointer and clicks. |
| `test_exit_keys.py` | `test_the_controller_does_nothing_without_the_focus_or_right_after_it_came` |  |  | The controller does nothing without the focus or right after it came. |
| `test_exit_keys.py` | `test_the_portals_touchpad_speed_is_read_from_its_settings` |  |  | The portals touchpad speed is read from its settings. |
| `test_exit_keys.py` | `test_the_portals_touchpad_speed_is_in_the_suites_settings_folder` |  |  | The portal keeps its settings in %APPDATA%\bc250-windows-suite. |
| `test_exit_keys.py` | `test_the_touchpads_mouse_sends_windows_mouse_input` |  |  | The moves of one report go as one input, a press and a release each as their own (SendInput's flags). |
| `test_exit_keys.py` | `test_a_mouse_windows_refused_stops_sending` |  |  | A mouse windows refused stops sending. |
| `test_exit_keys.py` | `test_off_windows_no_mouse_input_is_sent` |  |  | Off windows no mouse input is sent. |
| `test_full.py` | `test_the_line_leaves_out_what_the_board_does_not_report` |  |  | The line leaves out what the board does not report. |
| `test_full.py` | `test_the_clock_reads_as_the_portals` |  |  | The clock reads as the portals. |
| `test_full.py` | `test_the_controller_rests_behind_another_window` |  |  | The controller rests behind another window. |
| `test_full.py` | `test_an_info_text_is_read_from_the_couch` |  |  | An info text is read from the couch. |
| `test_full.py` | `test_another_app_keeps_its_small_popups` |  |  | Another app keeps its small popups. |
| `test_full.py` | `test_the_menu_shows_what_is_on_and_acts` |  |  | The menu shows what is on and acts. |
| `test_full.py` | `test_a_menu_of_words_alone_with_a_menu_behind_an_entry` |  |  | A menu of words alone with a menu behind an entry. |
| `test_full.py` | `test_a_dialog_darkens_its_window_only_while_it_is_open` |  |  | A dialog darkens its window only while it is open. |
| `test_full.py` | `test_the_hover_text_lets_the_picture_through` |  |  | 70 % dark in the window's color (owner, 01-01-2027). |
| `test_full.py` | `test_what_opens_over_the_view_is_as_dark_as_the_window` |  |  | Black in the suite's themes, not the lists' gray (owner, 26-12-2026). |
| `test_full.py` | `test_a_menu_takes_an_icon_and_opens_again` |  |  | A menu takes an icon and opens again. |
| `test_full.py` | `test_a_message_and_a_question_in_the_views_look` |  |  | A message and a question in the views look. |
| `test_full.py` | `test_a_message_closes_by_itself` |  |  | A message closes by itself. |
| `test_full.py` | `test_the_scale_of_an_app_without_a_full_window` |  |  | The scale of an app without a full window. |
| `test_full.py` | `test_the_way_back_to_the_portal_is_in_the_title_row` |  |  | A house left of Settings (owner, 27-12-2026). |
| `test_full.py` | `test_without_an_installed_portal_there_is_no_way_back` |  |  | Without an installed portal there is no way back. |
| `test_full.py` | `test_a_page_brings_its_own_symbols_contents_and_hint` |  |  | A page brings its own symbols contents and hint. |
| `test_full.py` | `test_the_focus_starts_on_what_can_be_done_and_follows_the_page` |  |  | The focus starts on what can be done and follows the page. |
| `test_full.py` | `test_one_page_has_no_page_buttons` |  |  | One page has no page buttons. |
| `test_full.py` | `test_the_parts_follow_the_windows_height` |  |  | The parts follow the windows height. |
| `test_full.py` | `test_a_table_follows_the_scale_and_lets_the_focus_leave_at_its_sides` |  |  | A table follows the scale and lets the focus leave at its sides. |
| `test_full.py` | `test_a_state_button_shows_its_state_as_caption_and_frame` |  |  | A state button shows its state as caption and frame. |
| `test_full.py` | `test_a_question_can_name_both_answers` |  |  | A question can name both answers. |
| `test_full.py` | `test_the_board_is_read_only_while_the_window_is_looked_at` |  |  | The board is read only while the window is looked at. |
| `test_full.py` | `test_every_symbol_draws` |  |  | Every symbol draws. |
| `test_full.py` | `test_the_box_of_a_running_game_draws_its_state` |  |  | The box of a running game draws its state. |
| `test_full.py` | `test_a_square_shows_its_picture_or_else_its_title` |  |  | A square shows its picture or else its title. |
| `test_full.py` | `test_a_long_question_goes_wider_and_stays_on_the_screen` |  |  | A long question goes wider and stays on the screen. |
| `test_full.py` | `test_the_batteries_of_the_connected_controllers` |  |  | The level comes from the controller's own report. |
| `test_full.py` | `test_the_wait_for_a_report_is_longer_than_the_time_between_two` |  |  | A DualSense Edge at rest sends a report every 60 to 90 ms over Bluetooth (read on Windows on BC-250, 01-01-2027). |
| `test_full.py` | `test_the_batteries_of_every_device_windows_has_a_level_of` |  |  | A mouse and a keyboard stand after the controllers, in Windows' order, each with its name. |
| `test_full.py` | `test_the_batteries_stand_in_the_title_row_when_the_app_asks` |  |  | The batteries stand in the title row when the app asks. |
| `test_full.py` | `test_a_low_battery_is_orange_and_a_full_one_green` |  |  | A low battery is orange and a full one green. |
| `test_full.py` | `test_a_row_is_unchecked_by_a_key_and_moves_the_focus` |  |  | A row is unchecked by a key and moves the focus. |
| `test_gamelog.py` | `test_the_levels_of_what_the_emulator_wrote` |  |  | The levels of what the emulator wrote. |
| `test_gamelog.py` | `test_how_a_game_ended` |  |  | How a game ended. |
| `test_gamelog.py` | `test_a_game_from_start_to_end` |  |  | A game from start to end. |
| `test_gamelog.py` | `test_the_last_games_own_log_is_left_out` |  |  | The last games own log is left out. |
| `test_gamelog.py` | `test_of_the_files_it_may_write_the_one_of_this_run_is_copied` |  |  | shadPS4 with a log per game: <the game's ID>.log, not the last game's shad_log.txt. |
| `test_gamelog.py` | `test_a_start_without_an_end_line_is_said_first` |  |  | A start without an end line is said first. |
| `test_gamelog.py` | `test_a_start_without_an_end_line_is_not_said_while_that_game_still_runs` |  |  | The emulator of this start, and what it started, are not the game before. |
| `test_gamelog.py` | `test_an_error_report_is_an_error_as_a_whole` |  |  | KytyPS5-Native's error report: its "--- Error ---" line, the error and the source line that ends it are ERROR; the build before it and the lines after it keep their own level. |
| `test_gamelog.py` | `test_the_log_turns_over_at_1_mb` |  |  | The log turns over at 1 mb. |
| `test_gamelog.py` | `test_the_event_logs_query_and_their_lines` |  |  | The event logs query and their lines. |
| `test_gamelog.py` | `test_memory_left_without_an_answer` |  |  | Memory left without an answer. |
| `test_gamelog.py` | `test_what_steam_passes_on_about_controllers_is_named` |  |  | What steam passes on about controllers is named. |
| `test_gamelog.py` | `test_what_a_monitor_says_of_itself` |  |  | What a monitor says of itself. |
| `test_gamelog.py` | `test_the_monitors_without_windows_own_names` |  |  | The line stays as it was when Windows gives no names, as in a session without a desktop. |
| `test_gamelog.py` | `test_who_asked_for_a_restart_without_the_user_and_the_pc` |  |  | Who asked for a restart without the user and the pc. |
| `test_gamepad.py` | `test_the_buttons_the_window_acts_on` |  |  | The buttons the window acts on. |
| `test_gamepad.py` | `test_a_held_direction_repeats` |  |  | A held direction repeats. |
| `test_gamepad.py` | `test_the_left_stick_moves_the_right_stick_does_not` |  |  | The left stick moves the right stick does not. |
| `test_gamepad.py` | `test_every_control_as_it_is` |  |  | For the controller test: buttons pressed and let go, the sticks from -1 to 1, the triggers from 0 to 1. |
| `test_gamepad.py` | `test_rt_pulled_is_one_press` |  |  | RT is the portal's Steam (owner, 30-10-2026): past halfway it is pressed, once, until it is let go (under 0.3). |
| `test_gamepad.py` | `test_lt_pulled_is_one_press_of_its_own` |  |  | LT is the portal's Screen (owner, 31-10-2026), pressed as RT is, each trigger on its own. |
| `test_gamepad.py` | `test_an_unplugged_pad_stops_a_held_direction` |  |  | An unplugged pad stops a held direction. |
| `test_gamepad.py` | `test_stick_direction` |  |  | Stick direction. |
| `test_gamepad.py` | `test_without_pygame_or_a_controller` |  |  | Without pygame or a controller. |
| `test_gamepad.py` | `test_the_gamepad_leaves_no_sdl_variables_behind` |  |  | What the app starts later must not get SDL's dummy drivers (the owner's machine, 22-11-2026). |
| `test_gamepad.py` | `test_a_controller_with_its_usb_ids` |  |  | Vendor and product stand in SDL's GUID, the low byte first. |
| `test_gone.py` | `test_the_desktop_message_names_the_file_and_what_to_do` |  |  | The desktop message names the file and what to do. |
| `test_hourly.py` | `test_the_startup_folder_is_the_one_windows_names` |  |  | Windows' known folder first, wherever a user or a policy put it; its standard place when Windows says none. |
| `test_hourly.py` | `test_windows_answers_for_the_startup_folder` |  |  | On the machine the tests run on, Windows names a Startup folder; nothing is written there. |
| `test_hourly.py` | `test_it_says_what_needs_the_user_and_opens_the_app_on_a_click` |  |  | It says what needs the user and opens the app on a click. |
| `test_hourly.py` | `test_a_check_that_fails_says_nothing` |  |  | A check that fails says nothing. |
| `test_hourly.py` | `test_what_it_starts_has_no_console_and_a_group_of_its_own` |  |  | What it starts has no console and a group of its own. |
| `test_hourly.py` | `test_one_check_per_app_and_user` |  |  | One check per app and user. |
| `test_instance.py` | `test_server_name_is_per_app_and_user` |  |  | Server name is per app and user. |
| `test_instance.py` | `test_nobody_running` |  |  | Nobody running. |
| `test_instance.py` | `test_forward_reaches_listener` |  |  | Forward reaches listener. |
| `test_instance.py` | `test_second_launch_raises_the_window` |  |  | Second launch raises the window. |
| `test_instance.py` | `test_launch_without_arguments_sends_the_plain_show_request` |  |  | Launch without arguments sends the plain show request. |
| `test_instance.py` | `test_second_launch_hands_over_its_arguments` |  |  | Second launch hands over its arguments. |
| `test_instance.py` | `test_arguments_without_a_handler_or_malformed_only_show` |  |  | Arguments without a handler or malformed only show. |
| `test_instance.py` | `test_first_launch_takes_the_lock` |  |  | First launch takes the lock. |
| `test_instance.py` | `test_launch_during_startup_waits_instead_of_opening_a_second_window` |  |  | Launch during startup waits instead of opening a second window. |
| `test_instance.py` | `test_another_app_asks_whether_it_is_busy_and_asks_it_to_close` |  |  | Another app asks whether it is busy and asks it to close. |
| `test_instance.py` | `test_an_instance_without_a_quit_does_not_answer` |  |  | An instance without a quit does not answer. |
| `test_keep.py` | `test_every_row_starts_as_delete_and_a_turns_it_to_keep_and_back` |  |  | Every row starts as delete and a turns it to keep and back. |
| `test_keep.py` | `test_rows_say_the_mark_what_it_is_and_the_size` |  |  | Rows say the mark what it is and the size. |
| `test_keep.py` | `test_sizes_read_as_a_person_reads_them` |  |  | Sizes read as a person reads them. |
| `test_keep.py` | `test_a_missing_path_has_no_size` |  |  | A missing path has no size. |
| `test_keep.py` | `test_delete_takes_files_and_folders_read_only_ones_too` |  |  | Delete takes files and folders read only ones too. |
| `test_keep_dialog.py` | `test_the_rows_and_their_marks` |  |  | The rows and their marks. |
| `test_kmd.py` | `test_the_layouts_are_the_drivers_to_the_byte` |  |  | bc250kmd_escape.h: 248 bytes for the governor with the metrics table, 216 for the monitor. |
| `test_kmd.py` | `test_only_the_boards_own_gpu_is_asked` |  |  | Another maker's adapter is closed again and never gets the question. |
| `test_kmd.py` | `test_the_governors_answer` |  |  | The governors answer. |
| `test_kmd.py` | `test_the_monitors_answer` |  |  | The CPU's own sensor, the warmer of the board's two thermistors, and each fan that turns. |
| `test_kmd.py` | `test_a_machine_without_the_board_is_looked_at_again_later` |  |  | A machine without the board is looked at again later. |
| `test_kmd.py` | `test_a_driver_that_refuses_gives_no_values` |  |  | Windows' own refusal (another layout, a driver installed again) closes the adapter. |
| `test_kmd.py` | `test_the_drivers_log_is_read_a_page_at_a_time` |  |  | From the line asked for, 64 lines at a time, until the driver gives none. |
| `test_kmd.py` | `test_the_logs_layout_is_the_drivers_to_the_byte` |  |  | The logs layout is the drivers to the byte. |
| `test_kmd_settings.py` | `test_the_store_of_the_board` |  |  | The store of the board. |
| `test_kmd_settings.py` | `test_a_store_that_is_not_the_boards` |  |  | A store that is not the boards. |
| `test_kmd_settings.py` | `test_another_catalog_is_read_and_named` |  |  | Another catalog is read and named. |
| `test_kmd_settings.py` | `test_a_value_the_driver_does_not_take_is_no_value` |  |  | A value the driver does not take is no value. |
| `test_kmd_settings.py` | `test_a_write_is_locked_checked_and_put_on_the_disk` |  |  | A write is locked checked and put on the disk. |
| `test_kmd_settings.py` | `test_what_the_driver_would_not_take_is_never_written` |  |  | What the driver would not take is never written. |
| `test_kmd_settings.py` | `test_a_store_an_install_keeps_is_left_alone` |  |  | A store an install keeps is left alone. |
| `test_kmd_settings.py` | `test_the_writers_lock_is_the_administrators_own` |  |  | On a name of the test's own, never the driver's. |
| `test_log_page.py` | `test_the_apps_log_first_then_the_emulators` |  |  | The apps log first then the emulators. |
| `test_log_page.py` | `test_clear_empties_the_log_shown` |  |  | Clear empties the log shown. |
| `test_log_page.py` | `test_without_an_emulator_log_yet` |  |  | Without an emulator log yet. |
| `test_nexus.py` | `test_amsterdam_time_is_cet_in_winter_and_cest_in_summer` |  |  | Amsterdam time is cet in winter and cest in summer. |
| `test_nexus.py` | `test_the_stamp_names_the_commit_and_its_time` |  |  | The stamp names the commit and its time. |
| `test_nexus.py` | `test_the_header_shows_the_stamp_without_a_version` |  |  | The header shows the stamp without a version. |
| `test_notice.py` | `test_the_banner_shows_on_every_screen_and_goes_after_its_time` |  |  | The banner shows on every screen and goes after its time. |
| `test_notice.py` | `test_a_second_show_replaces_the_first` |  |  | A second show replaces the first. |
| `test_notice.py` | `test_a_game_without_a_controller_is_told_once` |  |  | A game without a controller is told once. |
| `test_notice.py` | `test_a_controller_that_connects_takes_the_notice_away` |  |  | A controller that connects takes the notice away. |
| `test_notice.py` | `test_nothing_is_said_with_a_controller_or_without_a_reader` |  |  | Nothing is said with a controller or without a reader. |
| `test_notice.py` | `test_a_notice_that_cannot_show_does_not_stop_the_game` |  |  | A notice that cannot show does not stop the game. |
| `test_notify.py` | `test_the_message_comes_from_the_apps_icon` |  |  | The message comes from the apps icon. |
| `test_notify.py` | `test_without_a_notification_area_only_the_taskbar_button_asks` |  |  | Without a notification area only the taskbar button asks. |
| `test_particles.py` | `test_only_once_shown` |  |  | Nothing until the pill turns them on; then the particles and their tails. |
| `test_particles.py` | `test_no_particles_in_another_theme` |  |  | No particles in another theme. |
| `test_particles.py` | `test_the_picture_is_a_head_under_a_long_tail` |  |  | The head glows brightest at the bottom; the tail above it is fainter, and longer than the picture is wide. |
| `test_particles.py` | `test_they_fall_and_start_again_at_the_top` |  |  | They fall and start again at the top. |
| `test_particles.py` | `test_frames_only_while_the_window_has_the_focus` |  |  | 20 frames a second while the window is active and they show; none hidden, in another theme or once another window has the focus. |
| `test_particles.py` | `test_frames_after_a_theme_with_the_same_palette` |  |  | From Gunmetal Waves the frames start too (owner, 15-12-2026: the waves stood still). |
| `test_particles.py` | `test_still_while_inactive` |  |  | Without the focus a frame moves nothing: the view keeps its picture. |
| `test_pauses.py` | `test_only_what_runs_is_listed_and_nothing_is_checked` |  |  | Only what runs is listed and nothing is checked. |
| `test_pauses.py` | `test_one_question_stops_both_and_the_file_brings_them_back` |  |  | One question stops both and the file brings them back. |
| `test_pauses.py` | `test_nothing_chosen_asks_nothing` |  |  | Nothing chosen asks nothing. |
| `test_pauses.py` | `test_a_declined_prompt_changes_nothing` |  |  | A declined prompt changes nothing. |
| `test_pauses.py` | `test_the_command_puts_everything_back_in_order` |  |  | The command puts everything back in order. |
| `test_pauses.py` | `test_windows_update_is_stopped_again_at_every_look` |  |  | Windows turned it on again after three minutes, and an update came in a counted run (23-12-2026). |
| `test_pauses.py` | `test_a_script_of_the_app_runs_first_and_asks_nothing_by_itself` |  |  | A script of the app runs first and asks nothing by itself. |
| `test_pauses.py` | `test_our_own_task_is_there_before_an_updater_is_turned_off` |  |  | Without it, a board that stops in a game would never update its browsers again. |
| `test_pauses.py` | `test_windows_update_stops_only_for_an_app_that_asks_for_it` |  |  | Windows update stops only for an app that asks for it. |
| `test_pauses.py` | `test_windows_update_that_runs_on_is_named` |  |  | Windows update that runs on is named. |
| `test_pauses.py` | `test_windows_update_gets_its_start_back_and_the_task_is_there_first` |  |  | Windows update gets its start back and the task is there first. |
| `test_pc_games.py` | `test_the_game_itself_comes_before_its_launcher` |  |  | The game itself comes before its launcher. |
| `test_pc_games.py` | `test_the_registry_is_enough_without_gogs_file` |  |  | The registry is enough without gogs file. |
| `test_pc_games.py` | `test_an_addition_and_a_game_that_is_gone_are_left_out` |  |  | An addition and a game that is gone are left out. |
| `test_pc_games.py` | `test_a_game_is_every_program_in_its_folder` |  |  | A game is every program in its folder. |
| `test_pc_games.py` | `test_an_added_program_is_itself_and_what_it_started` |  |  | An added program is itself and what it started. |
| `test_pc_games.py` | `test_an_emulators_program_counts_for_the_game_it_plays` |  |  | An emulators program counts for the game it plays. |
| `test_pc_games.py` | `test_a_folder_that_starts_with_the_name_of_another_is_another_game` |  |  | A folder that starts with the name of another is another game. |
| `test_pc_games.py` | `test_only_what_is_not_in_that_state_yet_changes` |  |  | Only what is not in that state yet changes. |
| `test_pc_games.py` | `test_a_real_process_is_held_goes_on_and_ends` |  |  | A real process is held goes on and ends. |
| `test_picture_dialog.py` | `test_the_preview_is_scaled_down` |  |  | The preview is scaled down. |
| `test_picture_dialog.py` | `test_save_adds_the_ending` |  |  | Save adds the ending. |
| `test_picture_dialog.py` | `test_copy` |  |  | Copy. |
| `test_picture_dialog.py` | `test_share` |  |  | Share. |
| `test_picture_dialog.py` | `test_share_says_what_failed` |  |  | Share says what failed. |
| `test_picture_dialog.py` | `test_the_share_folder_is_the_apps_own` |  |  | The share folder is the apps own. |
| `test_picture_dialog.py` | `test_the_cross_closes_it` |  |  | The view shows it without a title bar: with a mouse alone there was no way out (owner, 01-01-2027). |
| `test_picture_dialog.py` | `test_the_cross_shows_where_there_is_no_title_bar` |  |  | The cross shows where there is no title bar. |
| `test_picture_dialog.py` | `test_the_camera_is_drawn` |  |  | The camera is drawn. |
| `test_platform.py` | `test_expand` |  |  | Expand. |
| `test_platform.py` | `test_the_suites_folders_on_windows` |  |  | The suites folders on windows. |
| `test_platform.py` | `test_an_apps_folder_is_in_the_suites` |  |  | Workspace rule 53: an app writes only into the suite's folders. |
| `test_platform.py` | `test_a_long_user_name_stays_within_the_path_budget` |  |  | Windows' 260 characters (long paths are off on most machines): the suite folder under a 20-character user name, with a venv holding PyQt6's deepest file, stays under PATH_BUDGET. |
| `test_platform.py` | `test_open_path_on_windows` |  |  | Open path on windows. |
| `test_platform.py` | `test_notify_hands_on_to_cores_notification` |  |  | platform.notify is the place the Bazzite suite has it: here it shows the notification of core's notify.py. |
| `test_platform.py` | `test_show_in_folder` |  |  | A saved screenshot shows itself (owner, 06-11-2026): Explorer with the file selected, else the folder. |
| `test_platform.py` | `test_powershell_command` |  |  | Powershell command. |
| `test_platform.py` | `test_powershell_argv_carries_the_script_encoded` |  |  | Powershell argv carries the script encoded. |
| `test_platform.py` | `test_powershell_gets_no_module_path_of_ours` |  |  | Powershell gets no module path of ours. |
| `test_platform.py` | `test_windows_powershell_keeps_its_own_modules` |  |  | Started from the Microsoft Store's PowerShell 7, Python had that PowerShell's modules in PSModulePath, and Windows PowerShell loaded its Utility: Get-FileHash was missing. |
| `test_platform.py` | `test_launch_in_terminal_on_windows_opens_powershell` |  |  | Launch in terminal on windows opens powershell. |
| `test_platform.py` | `test_launch_hidden_shows_no_window` |  |  | Launch hidden shows no window. |
| `test_platform.py` | `test_a_hidden_command_writes_its_lines_and_cannot_ask` |  |  | What an installer asks for its input, in a PowerShell of its own as the portal starts it: nobody can answer. |
| `test_platform.py` | `test_a_shortcut_is_windows` |  |  | A shortcut is windows. |
| `test_platform.py` | `test_powershell_reports_the_status` |  |  | The last program's exit code, 1 for PowerShell's own error, in the exit file (a quote in its path too). |
| `test_platform.py` | `test_make_shortcut_writes_a_link` |  |  | Make shortcut writes a link. |
| `test_platform.py` | `test_private_writes_the_users_folders_by_their_variable` |  |  | The privacy rule (owner, 29-10-2026: a folder on the screen showed the user's name): the user's folders as %LOCALAPPDATA%, %APPDATA% and %USERPROFILE%, wherever they are in the text. |
| `test_platform.py` | `test_a_program_started_outside_the_bundle_misses_its_dlls` |  |  | Windows itself: a child process finds a DLL by name in its parent's DLL directory, and not when it starts within outside_bundle(). |
| `test_platform.py` | `test_the_touch_keyboard_is_windows_only_and_needs_its_host` |  |  | R3's touch keyboard (owner, 31-10-2026): on a Windows without TabTip.exe, an OSError that says why; the host is started with Windows' shell. |
| `test_platform.py` | `test_the_built_in_screens_as_windows_has_them` |  |  | The device's own screen by its connection (owner, 07-11-2026): Windows' own answer. |
| `test_platform.py` | `test_the_screens_names_as_windows_has_them` |  |  | The screens names as windows has them. |
| `test_platform.py` | `test_a_screens_name_maker_and_preferred_mode` |  |  | Windows' answers with the test's own values: one screen that has them, and one that gives no name or mode. |
| `test_platform.py` | `test_the_preferred_mode_is_the_edids_first_timing` |  |  | Windows said 640x480 at 59.94 Hz for this TV, whose EDID says 3840x2160 at 60 Hz (owner's board, 01-01-2027). |
| `test_platform.py` | `test_a_window_and_its_monitor_as_windows_has_them` |  |  | window_rect, monitor_rect and fill_monitor, as WindowManager places a window: Windows' own answers. |
| `test_platform.py` | `test_a_program_started_beside_a_controller_reader_gets_none_of_its_variables` |  |  | Each reader has SDL's dummy drivers in the environment only while SDL starts. |
| `test_play.py` | `test_view_lb_and_rb_held_close_the_emulator` |  |  | One way out of every game (owner, 30-10-2026): View, LB and RB held together for two seconds ask the emulator's windows to close; a shorter hold does nothing of ours. |
| `test_play.py` | `test_view_and_menu_alone_are_left_to_the_system` |  |  | View and Menu are Windows' and Steam's guide button (owner, 30-10-2026: they opened their overlays over the game, whose focus they took): held, they close nothing; the play mode's chord is View, LB and RB. |
| `test_play.py` | `test_an_emulator_that_does_not_close_is_ended` |  |  | An emulator that does not close is ended. |
| `test_play.py` | `test_an_unplugged_pad_lets_go_of_the_buttons` |  |  | An unplugged pad lets go of the buttons. |
| `test_play.py` | `test_without_a_controller_reader_the_game_still_runs` |  |  | Without a controller reader the game still runs. |
| `test_play.py` | `test_the_launcher_of_a_release_and_of_the_checkout` |  |  | A release's shortcut starts the app's own program with --play; from the checkout, the venv's pythonw with tools\start.pyw (no terminal), which waits: Steam takes the game for ended otherwise. |
| `test_play.py` | `test_close_windows_closes_a_real_window` |  |  | WM_CLOSE to the windows of a process and its children: a Tk window (as an emulator's) closes as on Alt+F4. |
| `test_play.py` | `test_an_emulator_that_asks_before_it_quits_is_answered` |  |  | shadPS4 asks "Are you sure you want to quit?" after a close (the owner's Ally, 30-10-2026): a second later, while it still runs, Enter answers it, once; it then ends as on its own Quit. |
| `test_play.py` | `test_only_the_main_window_is_closed` |  |  | Steam's overlay has windows in the game's process: a close goes to the main window alone, not to a tool window beside it (as the overlay's). |
| `test_play.py` | `test_a_game_no_longer_there_is_missing` |  |  | A game renamed, moved or deleted after it was put in Steam (owner, 01-11-2026): the play mode shows core's gone screen instead of starting the emulator. |
| `test_play.py` | `test_a_notice_says_the_game_closes_before_it_is_closed` |  |  | Owner, 05-11-2026: show that the game is being quit. |
| `test_play.py` | `test_a_notice_that_cannot_show_never_stops_the_close` |  |  | A notice that cannot show never stops the close. |
| `test_play.py` | `test_the_emulators_windows_are_seen_to_every_half_second_until_the_quit` |  |  | What an emulator's windows need while the game runs (owner, 05-11-2026: Vita3K's library window minimized): windows() every WINDOWS_EVERY seconds with its process, what it says it did logged once, never after the quit. |
| `test_play.py` | `test_windows_that_fail_let_the_game_run` |  |  | Windows that fail let the game run. |
| `test_play.py` | `test_the_emulator_log_and_the_recording_keys_follow_the_game` |  |  | The emulator log (core's gamelog) begins with the controllers SDL sees and ends with the exit code; the recording keys (core's recorder) are looked at while the game runs and let go at its end. |
| `test_play.py` | `test_the_emulator_log_gets_the_controllers_with_their_ids` |  |  | The emulator log gets the controllers with their ids. |
| `test_play.py` | `test_without_a_controller_reader_the_log_says_the_controllers_were_not_read` |  |  | Without a controller reader the log says the controllers were not read. |
| `test_portal_link.py` | `test_the_program_is_the_installed_portals` |  |  | The program is the installed portals. |
| `test_portal_link.py` | `test_an_open_portal_comes_to_the_front` |  |  | An open portal comes to the front. |
| `test_portal_link.py` | `test_a_closed_portal_is_started` |  |  | A closed portal is started. |
| `test_portal_link.py` | `test_without_a_portal_nothing_starts` |  |  | Without a portal nothing starts. |
| `test_powerplan.py` | `test_the_real_plan_is_read` |  |  | The real plan is read. |
| `test_powerplan.py` | `test_off_windows_there_is_none` |  |  | Off windows there is none. |
| `test_presses.py` | `test_a_press_is_written_once_and_before_what_it_does` |  |  | A press is written once and before what it does. |
| `test_presses.py` | `test_each_kind_of_button_has_a_name` |  |  | Each kind of button has a name. |
| `test_presses.py` | `test_a_menus_entry_is_written_once_also_from_a_menu_in_it` |  |  | A menus entry is written once also from a menu in it. |
| `test_presses.py` | `test_somebodys_data_stays_out` |  |  | Somebodys data stays out. |
| `test_presses.py` | `test_the_log_keeps_no_widget_alive` |  |  | The log keeps no widget alive. |
| `test_processes.py` | `test_find_gives_only_the_programs_processes` |  |  | Find gives only the programs processes. |
| `test_processes.py` | `test_find_gives_nothing_when_windows_gives_no_list` |  |  | Find gives nothing when windows gives no list. |
| `test_processes.py` | `test_tree_lists_children_before_their_parents` |  |  | Tree lists children before their parents. |
| `test_processes.py` | `test_tree_survives_the_process_that_is_its_own_parent` |  |  | Windows' idle process (0) names itself as its parent. |
| `test_processes.py` | `test_end_ends_the_program_and_what_it_started` |  |  | End ends the program and what it started. |
| `test_processes.py` | `test_end_passes_over_a_process_that_is_gone_or_not_ours` |  |  | End passes over a process that is gone or not ours. |
| `test_processes.py` | `test_end_of_nothing_sends_nothing` |  |  | End of nothing sends nothing. |
| `test_processes.py` | `test_start_starts_the_game_by_itself_without_input_or_console` |  |  | Start starts the game by itself without input or console. |
| `test_processes.py` | `test_start_starts_in_the_folder_given` |  |  | Start starts in the folder given. |
| `test_processes.py` | `test_the_list_is_windows_own` |  |  | Off Windows there is no snapshot: OSError, which find() turns into no processes. |
| `test_programs.py` | `test_a_program_is_all_its_processes_and_the_largest_comes_first` |  |  | A program is all its processes and the largest comes first. |
| `test_programs.py` | `test_the_desktop_and_what_this_app_was_started_from_are_never_listed` |  |  | The desktop and what this app was started from are never listed. |
| `test_programs.py` | `test_an_old_number_is_no_parent` |  |  | Windows gives a number again: a program that came later did not start this one. |
| `test_programs.py` | `test_only_a_browser_or_a_launcher_is_a_reason_to_ask` |  |  | Only a browser or a launcher is a reason to ask. |
| `test_programs.py` | `test_the_line_names_the_large_ones` |  |  | The line names the large ones. |
| `test_programs.py` | `test_a_program_is_open_while_one_of_its_processes_is` |  |  | A program is open while one of its processes is. |
| `test_programs.py` | `test_only_a_launcher_other_than_steam_is_ended` |  |  | Only a launcher other than steam is ended. |
| `test_programs.py` | `test_the_log_has_every_program_once_with_all_its_memory` |  |  | The log has every program once with all its memory. |
| `test_programs.py` | `test_windows_gives_the_services_that_run` |  |  | Windows gives the services that run. |
| `test_recorder.py` | `test_the_keys_and_the_lines_the_window_shows` |  |  | The keys and the lines the window shows. |
| `test_recorder.py` | `test_f8_records_and_f10_saves` |  |  | F8 records and f10 saves. |
| `test_recorder.py` | `test_f9_records_at_60` |  |  | F9 records at 60. |
| `test_recorder.py` | `test_f11_saves_a_screenshot` |  |  | F11 saves a screenshot. |
| `test_recorder.py` | `test_f7_saves_a_burst_and_says_it_when_it_is_done` |  |  | Nothing is said over the game while the burst runs: the notice would be in its pictures. |
| `test_recorder.py` | `test_a_burst_that_saved_nothing_and_one_the_game_ended` |  |  | A burst that saved nothing and one the game ended. |
| `test_recorder.py` | `test_no_window_no_recording` |  |  | No window no recording. |
| `test_recorder.py` | `test_without_ffmpeg_it_says_so` |  |  | Without ffmpeg it says so. |
| `test_recorder.py` | `test_a_recording_that_stops_at_once_says_what_ffmpeg_said` |  |  | A recording that stops at once says what ffmpeg said. |
| `test_recorder.py` | `test_a_recording_cut_off_from_outside_names_its_video` |  |  | A recording cut off from outside names its video. |
| `test_recorder.py` | `test_a_recording_that_closed_its_video_by_itself` |  |  | A recording that closed its video by itself. |
| `test_recorder.py` | `test_a_recording_that_ended_without_a_video` |  |  | A recording that ended without a video. |
| `test_recorder.py` | `test_the_game_ending_saves_the_recording_and_lets_go_of_the_keys` |  |  | The game ending saves the recording and lets go of the keys. |
| `test_recorder.py` | `test_keys_another_program_holds_are_refused` |  |  | Keys another program holds are refused. |
| `test_recorder.py` | `test_the_recording_log_sits_beside_the_apps_log` |  |  | The recording log sits beside the apps log. |
| `test_recording.py` | `test_ffmpeg_is_the_one_on_the_path` |  |  | Ffmpeg is the one on the path. |
| `test_recording.py` | `test_what_ffmpeg_can_read_is_asked_of_ffmpeg` |  |  | What ffmpeg can read is asked of ffmpeg. |
| `test_recording.py` | `test_the_grabber_needs_gdigrab` |  |  | The grabber needs gdigrab. |
| `test_recording.py` | `test_the_file_name` |  |  | The file name. |
| `test_recording.py` | `test_the_lines_for_a_window_on_any_monitor` |  |  | The lines for a window on any monitor. |
| `test_recording.py` | `test_the_sound_format_windows_mixes_in` |  |  | The sound format windows mixes in. |
| `test_recording.py` | `test_the_largest_window_of_the_emulator` |  |  | The largest window of the emulator. |
| `test_recording.py` | `test_the_users_folders_as_windows_has_them` |  |  | The users folders as windows has them. |
| `test_recording.py` | `test_a_screenshot` |  |  | A screenshot. |
| `test_recording.py` | `test_a_recording_with_sound_stops_on_q` |  |  | A recording with sound stops on q. |
| `test_recording.py` | `test_a_recording_without_sound_where_it_cannot_be_read` |  |  | A recording without sound where it cannot be read. |
| `test_recording.py` | `test_an_ffmpeg_that_does_not_close_is_ended_and_its_video_repaired` |  |  | An ffmpeg that does not close is ended and its video repaired. |
| `test_recording.py` | `test_a_video_is_repaired_only_when_ffmpeg_did_not_close_it` |  |  | A video is repaired only when ffmpeg did not close it. |
| `test_recording.py` | `test_no_recording_without_gdigrab` |  |  | No recording without gdigrab. |
| `test_recording.py` | `test_what_ffmpeg_said_last` |  |  | What ffmpeg said last. |
| `test_recording.py` | `test_a_burst_is_one_ffmpeg_for_all_its_pictures` |  |  | Ten pictures, three a second, numbered from 01; a percent sign of the game's title stays one. |
| `test_sensors.py` | `test_a_reading_from_windows_answers` |  |  | A reading from windows answers. |
| `test_sensors.py` | `test_amds_driver_comes_first` |  |  | Amds driver comes first. |
| `test_sensors.py` | `test_the_boards_driver_fills_what_amds_driver_does_not` |  |  | The boards driver fills what amds driver does not. |
| `test_sensors.py` | `test_the_drivers_answers` |  |  | The drivers answers. |
| `test_sensors.py` | `test_an_smu_voltage_with_a_clock` |  |  | An smu voltage with a clock. |
| `test_sensors.py` | `test_a_fan_line_the_driver_marks_not_valid_is_no_fan` |  |  | A fan line the driver marks not valid is no fan. |
| `test_sensors.py` | `test_the_gpus_own_watts` |  |  | The dpm line's gfx part, in the form Win Game Benchmark's recorded answer has it. |
| `test_sensors.py` | `test_the_gpus_memory_is_its_own_and_what_it_takes_of_the_ram` |  |  | The gpus memory is its own and what it takes of the ram. |
| `test_sensors.py` | `test_the_fields_stand_in_bc250_bazzites_order_with_the_boards_own_last` |  |  | The fields stand in bc250 bazzites order with the boards own last. |
| `test_sensors.py` | `test_no_answer_from_the_driver_is_all_none` |  |  | No answer from the driver is all none. |
| `test_sensors.py` | `test_the_driver_is_asked_directly_without_its_tool` |  |  | The values of core's kmd as the rows show them (owner, 01-01-2027). |
| `test_sensors.py` | `test_the_driver_tool_asks_at_the_first_read_and_then_on_its_thread` |  |  | The driver tool asks at the first read and then on its thread. |
| `test_sensors.py` | `test_the_driver_tool_without_the_tool_or_with_a_failure` |  |  | The driver tool without the tool or with a failure. |
| `test_sensors.py` | `test_nothing_from_windows_is_all_none` |  |  | Nothing from windows is all none. |
| `test_sensors.py` | `test_the_gpu_load_is_the_busiest_engine` |  |  | Task Manager's GPU: an engine's use added up over the programs, the busiest engine wins, at most 100. |
| `test_sensors.py` | `test_the_cpu_load_needs_two_readings` |  |  | The cpu load needs two readings. |
| `test_sensors.py` | `test_sensors_reads_each_once_a_second` |  |  | Sensors reads each once a second. |
| `test_sensors.py` | `test_the_network_of_one_interface` |  |  | The network of one interface. |
| `test_sensors.py` | `test_no_kmt_call_when_amds_driver_has_the_gpu_temperature` |  |  | No kmt call when amds driver has the gpu temperature. |
| `test_sensors.py` | `test_no_kmt_call_when_the_boards_driver_has_the_gpu_temperature` |  |  | No kmt call when the boards driver has the gpu temperature. |
| `test_sensors.py` | `test_windows_own_readers_answer_on_windows` |  |  | On Windows every reader answers without an administrator: values where the machine has them, else None. |
| `test_settings.py` | `test_native_file_matches_old_location` |  |  | Native file matches old location. |
| `test_settings.py` | `test_ini_and_org_override` |  |  | Ini and org override. |
| `test_settings.py` | `test_geometry_round_trip` |  |  | Geometry round trip. |
| `test_settings.py` | `test_store_types_and_change_signal` |  |  | Store types and change signal. |
| `test_settings_page.py` | `test_the_boxes_the_values_and_a_change` |  |  | The boxes the values and a change. |
| `test_settings_page.py` | `test_a_value_the_app_does_not_offer_is_shown_as_it_is` |  |  | A value the app does not offer is shown as it is. |
| `test_settings_page.py` | `test_nothing_is_written_while_the_emulator_runs_or_the_file_refuses` |  |  | Nothing is written while the emulator runs or the file refuses. |
| `test_settings_page.py` | `test_the_window_holds_the_page` |  |  | The window holds the page. |
| `test_sharing.py` | `test_private_things_get_a_word` |  |  | Private things get a word. |
| `test_sharing.py` | `test_what_a_developer_needs_stays` |  |  | What a developer needs stays. |
| `test_sharing.py` | `test_a_name_that_tells_nothing_stays` |  |  | A name that tells nothing stays. |
| `test_sharing.py` | `test_the_zip_has_masked_copies_and_the_logs_stay` |  |  | The zip has masked copies and the logs stay. |
| `test_steam.py` | `test_the_binary_format_by_hand` |  |  | The binary format by hand. |
| `test_steam.py` | `test_the_entry_and_its_appid` |  |  | The entry and its appid. |
| `test_steam.py` | `test_the_shortcut_icon_is_the_png_beside_a_webp_icon` |  |  | The shortcut icon is the png beside a webp icon. |
| `test_steam.py` | `test_several_shortcuts_in_one_write` |  |  | Several shortcuts in one write. |
| `test_steam.py` | `test_update_keeps_the_play_time_and_remove_takes_the_artwork` |  |  | Update keeps the play time and remove takes the artwork. |
| `test_steam.py` | `test_a_shortcut_of_another_program_taken_out_takes_its_artwork` |  |  | A shortcut made before a game manager's play mode starts the emulator itself, so its number is another's than the change that takes it out (30-10-2026): the artwork under the number it has goes. |
| `test_steam.py` | `test_a_rename_keeps_artwork_whose_number_is_taken_again` |  |  | Two shortcuts that swap names: each number is in use after the change, so no artwork goes. |
| `test_steam.py` | `test_no_users_and_a_damaged_file` |  |  | No users and a damaged file. |
| `test_steam.py` | `test_find_steam` |  |  | Steam's folder counts once it has users in it: the folder given, else the one Steam's registry key names. |
| `test_steam.py` | `test_closed_for_a_change_and_started_again` |  |  | Closed for a change and started again. |
| `test_steam.py` | `test_steam_that_does_not_close_changes_nothing` |  |  | Steam that does not close changes nothing. |
| `test_steam.py` | `test_steam_running_reads_windows_process_list` |  |  | Steam running reads windows process list. |
| `test_steam.py` | `test_signed_in_while_steam_runs_and_its_key_names_an_account` |  |  | As the Windows Portable Suite's managers ask it: Steam keeps the account's number in its registry key while it is signed in, 0 otherwise. |
| `test_steam.py` | `test_steam_closes_and_starts_with_its_own_program` |  |  | Steam closes and starts with its own program. |
| `test_steam.py` | `test_installed_is_steams_program` |  |  | The portal's RT Steam shows only where Steam's program is (owner, 30-10-2026). |
| `test_steam.py` | `test_a_shortcut_is_started_by_its_game_id` |  |  | A game started from its manager goes through Steam (owner, 29-10-2026): steam://rungameid/ with the shortcut's appid in the high half. |
| `test_steam.py` | `test_the_number_of_a_shortcut_as_steams_file_has_it` |  |  | What Start game hands to play_url() (owner, 12-11-2026): the shortcut's appid from Steam's own file, its 32 bits; from its program and name when the file names none; None for a game that has no shortcut. |
| `test_steam.py` | `test_play_starts_steam_first_and_waits_for_the_game` |  |  | Start game with Steam closed (owner's board, 20-11-2026: Steam came up and the game never started): Steam is started and waited for, then the game's address is given, again while the game does not run. |
| `test_steam.py` | `test_play_says_what_went_wrong` |  |  | Play says what went wrong. |
| `test_steam.py` | `test_a_game_in_steam_more_than_once_is_counted_and_one_is_left` |  |  | Owner, 20-11-2026 ("multiple entries for the same game in Steam"): doubles() says how many shortcuts a game has too many, and writing the game again leaves one, with the latest play time; the others' shortcuts stay. |
| `test_steam.py` | `test_steam_starts_without_our_sdl_variables` |  |  | Steam started with SDL's dummy video driver crashed on every window (the owner's machine, 22-11-2026). |
| `test_steam.py` | `test_steams_folder_on_windows` |  |  | None off Windows. |
| `test_steam_art.py` | `test_steams_sizes_and_the_icon_as_logo` |  |  | Steams sizes and the icon as logo. |
| `test_steam_art.py` | `test_a_webp_icon_is_the_logo_as_png` |  |  | Steam's grid files are PNG: an app's WebP icon goes in as PNG, the same picture. |
| `test_steam_art.py` | `test_the_background_takes_the_icons_colour` |  |  | The background takes the icons colour. |
| `test_steam_art.py` | `test_a_long_title_fits` |  |  | A long title fits. |
| `test_steam_art.py` | `test_without_the_icon` |  |  | Without the icon. |
| `test_symbols.py` | `test_the_black_design` |  |  | CU Unlock's colors (owner, 04-12-2026; 06-12-2026 here): black, silver text, #333333 lines; the amber the accent, orange for red. |
| `test_symbols.py` | `test_a_state_symbol_is_green_when_well_and_orange_otherwise` |  |  | A state symbol is green when well and orange otherwise. |
| `test_symbols.py` | `test_a_state_symbol_names_what_the_state_leaves_out` |  |  | A state symbol names what the state leaves out. |
| `test_symbols.py` | `test_each_drawing_lies_inside_the_ring` |  |  | The sign is in the middle square, half the symbol, and the circle around it stays black. |
| `test_symbols.py` | `test_a_state_info_opens_its_state_on_a_click` |  |  | The header holds no words (owner, 08-12-2026): the state is the sign's color, and a click opens its text. |
| `test_symbols.py` | `test_the_info_symbol_is_cu_unlocks` |  |  | An italic i in silver in the ring, 28 px, its text in a silver frame, no style sheet of its own. |
| `test_symbols.py` | `test_cores_symbols_are_cu_unlocks` |  |  | Every app's symbols take CU Unlock's look (owner, 05-12-2026): core's info, refresh and share symbols are round symbols of 28 px, drawn without a style sheet. |
| `test_symbols.py` | `test_cores_symbols_draw_a_ring_on_the_window` |  |  | The circle is the window's color and its edge the ring, as CU Unlock's. |
| `test_symbols.py` | `test_the_ring_shows_in_every_suite_theme` |  |  | A dark theme's edge is as dark as its black window: the ring takes #333333 there, so it can be seen. |
| `test_text.py` | `test_fmt_numbered_and_reordered` |  |  | Fmt numbered and reordered. |
| `test_text.py` | `test_fmt_single_pass_and_out_of_range` |  |  | Fmt single pass and out of range. |
| `test_text.py` | `test_fill_only_known_names` |  |  | Fill only known names. |
| `test_text.py` | `test_fill_single_pass` |  |  | Fill single pass. |
| `test_text.py` | `test_plain_tooltip_escapes` |  |  | Plain tooltip escapes. |
| `test_text.py` | `test_window_title` |  |  | Window title. |
| `test_theme.py` | `test_the_default_is_portable` |  |  | The default is portable. |
| `test_theme.py` | `test_a_chosen_theme_is_kept` |  |  | A chosen theme is kept. |
| `test_theme.py` | `test_an_unknown_theme_is_the_default` |  |  | An unknown theme is the default. |
| `test_theme.py` | `test_five_themes` |  |  | Five themes. |
| `test_theme.py` | `test_gunmetal_waves_is_gunmetal_with_waves` |  |  | Gunmetal Waves (owner, 14-12-2026): Gunmetal's colors, with six slow lines in the logo's purple and the suite's orange, glowing and 90 % transparent; no other theme has them. |
| `test_theme.py` | `test_a_theme_can_have_a_color_for_its_check_boxes` |  |  | Fusion draws a check box's frame from the window's color, which does not show on black. |
| `test_theme.py` | `test_the_file_is_in_the_suites_settings_folder` |  |  | The file is in the suites settings folder. |
| `test_theme.py` | `test_apply_theme` |  |  | Apply theme. |
| `test_theme.py` | `test_surface_style` |  |  | Surface style. |
| `test_theme.py` | `test_muted_lies_between_text_and_window` |  |  | Muted lies between text and window. |
| `test_theme.py` | `test_hover_focus_and_chosen_borders_are_silver` |  |  | Every border under the mouse, with the focus or on the chosen tab is silver (owner, 05-11-2026), a darker silver on the light theme, never the accent; a theme without an outline of its own (the Windows design's amber, Nexus's) keeps its accent. |
| `test_theme.py` | `test_dark_themes_take_cu_unlocks_window_text_pills_and_menus` |  |  | The apps' dark themes have a black window, silver text, the pills' sheen and a black menu (owner, 06-12-2026). |
| `test_theme.py` | `test_portable_keeps_its_amber` |  |  | Portable keeps its amber. |
| `test_theme.py` | `test_the_portal_keeps_its_own_design` |  |  | The apps' design changes leave the portal alone (owner, 05-12-2026): its pills as before, with Qt's own menus. |
| `test_theme.py` | `test_every_portal_theme_holds_the_portals_own_colors` |  |  | Every color of the portal is in PORTAL_THEMES (owner, 05-12-2026): its own ones the same in each theme. |
| `test_theme.py` | `test_windows_font_is_what_windows_reports` |  |  | The tests' offscreen platform takes Windows' message font (the apps' conftest): a family and a size in points on Windows, none elsewhere. |
| `test_updates.py` | `test_repo_slug` |  |  | Repo slug. |
| `test_updates.py` | `test_version_tuple` |  |  | Version tuple. |
| `test_updates.py` | `test_latest_without_prefix_uses_latest_endpoint` |  |  | Latest without prefix uses latest endpoint. |
| `test_updates.py` | `test_prefix_picks_this_apps_newest_release` |  |  | Prefix picks this apps newest release. |
| `test_updates.py` | `test_prefix_without_match` |  |  | Prefix without match. |
| `test_updates.py` | `test_prefix_follows_pages_until_found` |  |  | Prefix follows pages until found. |
| `test_updates.py` | `test_prefix_stops_at_the_last_page` |  |  | Prefix stops at the last page. |
| `test_updates.py` | `test_prefix_gives_up_after_max_pages` |  |  | Prefix gives up after max pages. |
| `test_updates.py` | `test_errors_never_raise` |  |  | Errors never raise. |
| `test_updates.py` | `test_an_answer_that_is_not_a_release_is_not_called_no_connection` |  |  | An answer that is not a release is not called no connection. |
| `test_updates.py` | `test_unexpected_tag` |  |  | Unexpected tag. |
| `test_updates.py` | `test_status` |  |  | Status. |
| `test_updates.py` | `test_checker_runs_job_off_thread` |  |  | Checker runs job off thread. |
| `test_updates.py` | `test_checker_survives_an_error_in_the_job` |  |  | A job that raises: the error goes to sys.excepthook (the app's log), failed(error) is emitted instead of finished, and the checker is free for the next job. |
| `test_updates.py` | `test_failure_text` |  |  | Failure text. |
| `test_waves.py` | `test_only_the_view_has_them` |  |  | Only the portal's main view (owner, 14-12-2026): an app's window or a dialog looks as in Gunmetal. |
| `test_waves.py` | `test_a_theme_without_waves_draws_none` |  |  | A theme without waves draws none. |
| `test_waves.py` | `test_a_view_with_a_wallpaper_has_none` |  |  | A view with a wallpaper has none. |
| `test_waves.py` | `test_still_while_the_window_is_not_active` |  |  | The still picture: no frames while the window does not have the focus, and the same picture each paint. |
| `test_waves.py` | `test_frames_only_while_the_window_has_the_focus` |  |  | Frames while the view's window is active in a theme with waves; none in another theme or once another window, as a game, has the focus. |
| `test_waves.py` | `test_frames_after_a_theme_with_the_same_palette` |  |  | From Gunmetal the frames start too (owner, 15-12-2026: the waves stood still). |
| `test_waves.py` | `test_the_cross_section_is_one_column_of_glow` |  |  | A line is its cross-section stamped along the wave: one column wide, brightest in the middle, without the rows too faint to show. |
| `test_waves.py` | `test_a_paint_of_part_of_the_view_draws_that_part` |  |  | A label's repaint draws only the columns under it: the same pixels there as a full paint. |
| `test_widgets.py` | `test_status_pill_colours` |  |  | The theme's surface; the state a colored left edge, the edge's color for neutral. |
| `test_widgets.py` | `test_status_text_colours` |  |  | Status text colours. |
| `test_widgets.py` | `test_status_text_with_a_name_shows_the_name_alone` |  |  | The dot shows the state (owner, 22-11-2026): the name stays, the state opens the tooltip. |
| `test_widgets.py` | `test_metric_box` |  |  | Metric box. |
| `test_widgets.py` | `test_pill_is_a_metric_box_that_clicks` |  |  | A click, Enter or Space emits clicked; the silver outline under the mouse or the keyboard focus. |
| `test_widgets.py` | `test_a_pill_that_cannot_be_clicked_looks_muted` |  |  | Only a disabled pill's text is muted (a rule on the pill's own state would mute every pill: Qt ignores an ancestor's pseudo-state); enabled again, it is bright again. |
| `test_widgets.py` | `test_same_width_follows_the_widest` |  |  | Same width follows the widest. |
| `test_widgets.py` | `test_set_button_active_keeps_height` |  |  | Set button active keeps height. |
| `test_widgets.py` | `test_accent_button` |  |  | Accent button. |
| `test_widgets.py` | `test_terminal_follows_end_only_when_at_end` |  |  | Terminal follows end only when at end. |
| `test_widgets.py` | `test_text_dialog` |  |  | Text dialog. |
| `test_widgets.py` | `test_tooltip_follows_window_and_survives_its_deletion` |  |  | Tooltip follows window and survives its deletion. |
| `test_widgets.py` | `test_long_tooltip_wraps` |  |  | Long tooltip wraps. |
| `test_widgets.py` | `test_a_long_tooltip_goes_wider_and_shows_all_of_its_text` |  |  | The window keeps the whole text: Qt cut it at two thirds of the screen's height (found 26-12-2026). |
| `test_widgets.py` | `test_tooltip_border_is_the_outline` |  |  | Framed in the theme's outline, silver in the suite's themes, not the accent (owner, 07-11-2026); a theme without an outline of its own (the Windows design's amber, Nexus's) keeps its accent. |
| `test_widgets.py` | `test_tooltip_never_covers_the_cursor` |  |  | Tooltip never covers the cursor. |
| `test_widgets.py` | `test_tooltip_lets_clicks_through` |  |  | Tooltip lets clicks through. |
| `test_widgets.py` | `test_item_view_tooltip_text` |  |  | Item view tooltip text. |
| `test_widgets.py` | `test_tab_tooltip_text` |  |  | A tab's tooltip (setTabToolTip) in the rounded style too (owner, 26-10-2026: the portal's tabs showed Qt's plain one); between the tabs the bar's own, or nothing. |
| `test_widgets.py` | `test_tooltip_filter_is_removed_when_the_app_quits` |  |  | Tooltip filter is removed when the app quits. |
| `test_widgets.py` | `test_tooltip_filter_is_removed_by_uninstall` |  |  | The test sessions' teardown (conftest.py): the app's filter off, so it sees no more events. |
| `test_widgets.py` | `test_manual_tooltip_uses_installed_instance` |  |  | Manual tooltip uses installed instance. |
| `test_widgets.py` | `test_app_header_layout` |  |  | From the left edge, no icon (owner, 04-12-2026): the title row (name, states, actions and the info symbol with the version, owner 05-12-2026) and the second row under it. |
| `test_widgets.py` | `test_app_header_title_lines_up_with_the_second_row` |  |  | The title's text starts where the second row's does: no padding pushes it to the right. |
| `test_widgets.py` | `test_a_wrapped_labels_minimum_height_follows_its_width` |  |  | A plain wrapped QLabel reports one line as its minimum, whatever it wraps to; a WrappedLabel reports the lines it needs at its width (owner, 24-10-2026: the Settings tab squeezed under a three-line introduction). |
| `test_widgets.py` | `test_an_apps_own_theme` |  |  | An app that is not a suite's (Nexus Releases) draws the widgets with its own theme: the surfaces, the muted text and the accent follow set_theme(), and create_app(theme=) sets it (owner, 26-10-2026: a Nexus app takes Nexus's design). |
| `test_widgets.py` | `test_info_button_opens_its_text_below_it` |  |  | The info symbol (owner, 01-11-2026): a click opens the text in a popup that stays; links work in it. |
| `test_widgets.py` | `test_action_pill_stands_in_for_a_button` |  |  | Action pill stands in for a button. |
| `test_widgets.py` | `test_wheel_guard_leaves_a_value_until_a_click` |  |  | Over a list, a number field or a slider without the focus, the wheel changes nothing and the turn is left ignored, which QApplication::notify then hands to the parent (the page scrolls). |

## dev/dash

64 tests in 7 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_bigview.py` | `test_the_sizes_are_the_portals` |  |  | The sizes are the portals. |
| `test_bigview.py` | `test_the_scale_follows_the_height_as_the_portals` |  |  | The scale follows the height as the portals. |
| `test_icons.py` | `test_a_suite_with_category_icons_is_told_apart` |  |  | A suite with category icons is told apart. |
| `test_icons.py` | `test_whole_set_runs_first_then_each_size_in_order` |  |  | Whole set runs first then each size in order. |
| `test_icons.py` | `test_icon_names_match_the_nexus_tool` |  |  | Icon names match the nexus tool. |
| `test_icons.py` | `test_dialog_runs_the_conversions_and_shows_their_output` |  |  | Dialog runs the conversions and shows their output. |
| `test_icons.py` | `test_dialog_stops_at_the_first_failure` |  |  | Dialog stops at the first failure. |
| `test_icons.py` | `test_dialog_on_a_suite_without_category_icons_is_greyed_out` |  |  | Dialog on a suite without category icons is greyed out. |
| `test_icons.py` | `test_dialog_converts_real_images_in_a_copy_of_the_icons` |  |  | The whole way, with the suite's own tool on a copy of its icons and the apps' copies. |
| `test_local.py` | `test_launch_targets` |  |  | Launch targets. |
| `test_local.py` | `test_changes_board_follows_the_manifest` |  |  | Changes board follows the manifest. |
| `test_local.py` | `test_portal_target` |  |  | Portal target. |
| `test_local.py` | `test_this_checkouts_portal` |  |  | This checkouts portal. |
| `test_local.py` | `test_docs_target` |  |  | Docs target. |
| `test_local.py` | `test_docs_target_on_the_network` |  |  | Docs target on the network. |
| `test_local.py` | `test_network_addresses_leave_out_loopback` |  |  | Network addresses leave out loopback. |
| `test_local.py` | `test_the_portal_is_the_first_icon_then_the_apps_then_the_wiki` |  |  | The portal is the first icon then the apps then the wiki. |
| `test_local.py` | `test_a_click_runs_an_app_from_the_checkout` |  |  | A click runs an app from the checkout. |
| `test_local.py` | `test_an_open_portal_is_warned_about_and_not_started_again` |  |  | An open portal is warned about and not started again. |
| `test_local.py` | `test_a_wiki_is_served_and_opens_once_it_is_up` |  |  | A wiki is served and opens once it is up. |
| `test_local.py` | `test_the_wiki_on_the_network` |  |  | The wiki on the network. |
| `test_local.py` | `test_start_local_keeps_the_output_in_a_log` |  |  | Start local keeps the output in a log. |
| `test_local.py` | `test_instance_running_sees_a_listening_app_and_does_not_disturb_it` |  |  | Instance running sees a listening app and does not disturb it. |
| `test_local.py` | `test_this_checkouts_suite_has_its_apps_and_wiki` |  |  | This checkouts suite has its apps and wiki. |
| `test_main_window.py` | `test_the_icons_are_nexus_at_512_and_128_px` |  |  | The icons are nexus at 512 and 128 px. |
| `test_main_window.py` | `test_the_checkout_is_the_suite_with_its_development_apps` |  |  | The checkout is the suite with its development apps. |
| `test_main_window.py` | `test_the_window_lists_the_apps_then_the_suites_tools` |  |  | The window lists the apps then the suites tools. |
| `test_main_window.py` | `test_an_app_without_run_ps1_is_off` |  |  | An app starts with its run.ps1: one without it is off and says so. |
| `test_main_window.py` | `test_a_click_on_an_app_starts_it_and_says_so` |  |  | A click on an app starts it and says so. |
| `test_main_window.py` | `test_a_click_on_a_tool_opens_its_dialog_on_the_suite` |  |  | A click on a tool opens its dialog on the suite. |
| `test_main_window.py` | `test_a_checkout_without_tools_or_apps` |  |  | A checkout without tools or apps. |
| `test_main_window.py` | `test_start_runs_the_apps_script_in_its_folder_with_a_log` |  |  | The script really runs: PowerShell started without a console (DETACHED_PROCESS) quit at once with code 0. |
| `test_main_window.py` | `test_the_logs_are_in_the_suites_folder` |  |  | %LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows (workspace rule 53). |
| `test_main_window.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |
| `test_main_window.py` | `test_the_info_names_every_development_app` |  |  | The info names every development app. |
| `test_main_window.py` | `test_the_view_is_the_portals_big_picture` |  |  | The view is the portals big picture. |
| `test_main_window.py` | `test_the_keys_move_the_focus_and_change_the_tab` |  |  | The keys move the focus and change the tab. |
| `test_main_window.py` | `test_minimize_and_close_are_the_portals_symbols` |  |  | Minimize and close are the portals symbols. |
| `test_main_window.py` | `test_a_short_name_drops_what_the_icon_says` |  |  | A short name drops what the icon says. |
| `test_main_window.py` | `test_a_tile_is_as_high_as_what_its_tab_shows` |  |  | A tile is as high as what its tab shows. |
| `test_main_window.py` | `test_a_right_click_on_a_tile_opens_its_menu` |  |  | Open and Shortcut to Desktop, as the portal's tile has them (owner, 01-01-2027). |
| `test_main_window.py` | `test_a_shortcut_that_cannot_be_made_is_grayed_and_says_why` |  |  | A shortcut that cannot be made is grayed and says why. |
| `test_replace.py` | `test_nobody_open` |  |  | Nobody open. |
| `test_replace.py` | `test_the_open_window_closes_when_asked_and_only_then` |  |  | The open window closes when asked and only then. |
| `test_replace.py` | `test_a_dashboard_that_does_not_answer_is_ended` |  |  | A dashboard that does not answer is ended. |
| `test_shortcuts.py` | `test_the_shortcut_starts_the_app_in_the_checkout_without_a_terminal` |  |  | The shortcut starts the app in the checkout without a terminal. |
| `test_shortcuts.py` | `test_it_is_the_shortcut_of_the_apps_own_installer` |  |  | install.ps1 writes the same name, program, arguments and icon, so its --uninstall removes this one too. |
| `test_shortcuts.py` | `test_the_icon_is_the_apps_picture_and_is_written_once` |  |  | The icon is the apps picture and is written once. |
| `test_shortcuts.py` | `test_the_desktop_is_a_folder_of_the_user` |  |  | The desktop is a folder of the user. |
| `test_tours.py` | `test_every_program_of_the_manifest_once_in_its_order` |  |  | Every program of the manifest once in its order. |
| `test_tours.py` | `test_an_app_the_manifest_does_not_list_comes_after_with_its_own_name` |  |  | tools/app_tour.py also takes an app's folder under apps/: an app not pinned yet has a tour too. |
| `test_tours.py` | `test_the_commands_carry_the_options` |  |  | The commands carry the options. |
| `test_tours.py` | `test_a_size_other_than_1080p_is_passed_on_and_names_the_video` |  |  | --size goes to the scripts only for 1440p and 2160p, so an older checkout's scripts still run at 1080p; the video is then named as the scripts name it, -2160p before .mp4. |
| `test_tours.py` | `test_the_videos_go_to_the_folder_windows_knows` |  |  | Your Videos folder as Windows names it (a known folder, also when moved), never a path written in code. |
| `test_tours.py` | `test_bash_is_git_bash_found_through_git` |  |  | Never the bash on PATH, which is often WSL's: git's exec path <Git>/mingw64/libexec/git-core gives <Git>/bin/bash.exe. |
| `test_tours.py` | `test_without_git_bash_the_dialog_says_what_to_install` |  |  | Without git bash the dialog says what to install. |
| `test_tours.py` | `test_the_dialogs_record_at_the_chosen_size` |  |  | The dialogs record at the chosen size. |
| `test_tours.py` | `test_the_apps_dialog_records_the_ticked_apps_one_after_another` |  |  | The apps dialog records the ticked apps one after another. |
| `test_tours.py` | `test_a_failed_run_is_named_and_the_next_one_still_runs` |  |  | A failed run is named and the next one still runs. |
| `test_tours.py` | `test_stop_ends_the_recording_and_what_it_started` |  |  | Stop ends the script's job: also the program it started in the background, which taskkill /T does not find once its parent has ended. |
| `test_tours.py` | `test_the_portal_dialog_records_into_videos_with_the_wiki_copy` |  |  | The portal dialog records into videos with the wiki copy. |
| `test_tours.py` | `test_the_portal_dialog_says_that_the_wiki_keeps_its_old_copy` |  |  | The portal dialog says that the wiki keeps its old copy. |
| `test_tours.py` | `test_the_portal_dialog_opens_the_newest_video_and_its_folder` |  |  | Play and Open folder work without a recording in this window (owner, 16-12-2026): Nexus Release Tool records only the wiki's copy, in the checkout, and the Videos folder stays empty. |
| `test_tours.py` | `test_a_checkout_without_the_tour_scripts_gets_the_dialog_grayed_out` |  |  | Without record-tour.sh the dialog says so and records nothing. |

## dev/deps

130 tests in 6 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_dependencies.py` | `test_catalog_lists_python_and_external_dependencies` |  |  | Catalog lists python and external dependencies. |
| `test_dependencies.py` | `test_app_has_the_standard_layout` |  |  | A Nexus app in dev/deps, its catalog per suite (owner, 07-11-2026: the suite's Dependency Checker moved here). |
| `test_dependencies.py` | `test_catalog_matches_all_runtime_requirement_manifests` |  |  | Catalog matches all runtime requirement manifests. |
| `test_dependencies.py` | `test_catalog_apps_match_the_portal_manifest` |  |  | Names and launchers come from portal/apps.toml (name, detect), so an installed app is found. |
| `test_dependencies.py` | `test_every_tool_names_its_need_and_root` |  |  | Every tool names its need and root. |
| `test_dependencies.py` | `test_the_sample_has_a_tool_of_every_probe` |  |  | The sample has a tool of every probe. |
| `test_dependencies.py` | `test_catalog_tools_are_used_by_the_apps_that_list_them` |  |  | Each tool is named in the code of each owner: an app's folder, or core's or the portal's at the root, or for the Portal Tour its tools/*tour* files. |
| `test_dependencies.py` | `test_every_manager_that_checks_for_the_runtime_is_in_the_catalog` |  |  | A manager whose emulator needs the Visual C++ runtime names its files (RUNTIME_DLLS). |
| `test_dependencies.py` | `test_unknown_owner_and_need_are_catalog_errors` |  |  | Unknown owner and need are catalog errors. |
| `test_dependencies.py` | `test_installed_apps_are_the_ones_whose_launcher_exists` |  |  | A Windows app is a program that carries its Python packages inside: its environment is its program's folder. |
| `test_dependencies.py` | `test_any_launcher_of_an_app_will_do` |  |  | Any launcher of an app will do. |
| `test_dependencies.py` | `test_core_is_installed_with_any_app` |  |  | core has no launcher: the tools it runs are needed while any app is installed, and not without one. |
| `test_dependencies.py` | `test_an_owner_in_the_checkout_counts_while_its_file_is_there` |  |  | The Portal Tour: recording it needs tools, and it is there while the checkout has tools/record-tour.sh. |
| `test_dependencies.py` | `test_the_catalogs_tour_needs_ffmpeg_and_the_speech_engine` |  |  | The catalogs tour needs ffmpeg and the speech engine. |
| `test_dependencies.py` | `test_the_speech_engine_is_found_only_with_every_part` |  |  | Its Python, its three packages and the model's two files, as Nexus TTS checks them (engine_setup.installed()); %LOCALAPPDATA% is a temp folder here. |
| `test_dependencies.py` | `test_the_speech_engine_entry_matches_nexus_tts` |  |  | The locations are the ones dev/text's engine_setup.installed() checks: a change there changes the catalog. |
| `test_dependencies.py` | `test_venv_python_is_in_scripts` |  |  | Venv python is in scripts. |
| `test_dependencies.py` | `test_an_installed_program_has_the_versions_its_notices_name` |  |  | A Windows app carries its packages; the notices beside its program name each package with its version. |
| `test_dependencies.py` | `test_the_release_builds_notices_head_is_the_one_read` |  |  | tools/build_release.py writes the head this reader takes: name, version, license in parentheses. |
| `test_dependencies.py` | `test_environment_versions_read_site_packages` |  |  | Environment versions read site packages. |
| `test_dependencies.py` | `test_packages_are_checked_in_each_app_environment` |  |  | A package of an app with its own venv is found there, not reported missing from the shared one. |
| `test_dependencies.py` | `test_packages_of_apps_that_are_not_installed_are_not_needed` |  |  | Packages of apps that are not installed are not needed. |
| `test_dependencies.py` | `test_package_version_that_misses_the_requirement_is_reported` |  |  | Package version that misses the requirement is reported. |
| `test_dependencies.py` | `test_package_checks_preserve_independent_results` |  |  | Package checks preserve independent results. |
| `test_dependencies.py` | `test_satisfies` |  |  | Satisfies. |
| `test_dependencies.py` | `test_tool_check_reports_path` |  |  | Tool check reports path. |
| `test_dependencies.py` | `test_a_program_is_found_on_path` |  |  | find_executable is Windows' own search of PATH; nothing else is searched. |
| `test_dependencies.py` | `test_a_program_is_found_where_its_download_is_unpacked` |  |  | Xenia's download is unpacked into the manager's folder, on no PATH: found at the catalog's location. |
| `test_dependencies.py` | `test_a_library_is_found_by_its_file` |  |  | The "path" probe: a file that is not a program, found at its location with %SystemRoot% filled in. |
| `test_dependencies.py` | `test_the_suites_catalog_lists_windows_programs` |  |  | The suite's own catalog names what the portal and core run on Windows. |
| `test_dependencies.py` | `test_a_program_is_found_by_its_app_paths_entry` |  |  | Brave Browser is on no PATH: Windows finds it by the App Paths entry of brave.exe, and so does the check. |
| `test_dependencies.py` | `test_steam_is_found_in_the_folder_its_key_names` |  |  | Steam's folder comes from its own registry key, the user's only, as core finds it; else from the location. |
| `test_dependencies.py` | `test_the_registry_is_read_for_the_user_first_then_the_machine` |  |  | The registry is read for the user first then the machine. |
| `test_dependencies.py` | `test_either_build_will_do` |  |  | Either build will do. |
| `test_dependencies.py` | `test_latest_pypi_version_uses_project_json` |  |  | Latest pypi version uses project json. |
| `test_dependencies.py` | `test_bad_pypi_response_is_an_explicit_check_error` |  |  | Bad pypi response is an explicit check error. |
| `test_dependencies.py` | `test_known_vulnerabilities_merge_aliases_and_link_the_cve` |  |  | OSV.dev has a GHSA and a PYSEC entry for one CVE: shown once, under the CVE ID, linked to Snyk. |
| `test_dependencies.py` | `test_no_known_vulnerabilities` |  |  | No known vulnerabilities. |
| `test_dependencies.py` | `test_vulnerabilities_are_checked_once_per_installed_version` |  |  | Vulnerabilities are checked once per installed version. |
| `test_dependencies.py` | `test_a_failed_vulnerability_check_is_not_reported_as_clean` |  |  | A failed vulnerability check is not reported as clean. |
| `test_dependencies.py` | `test_too_old_only_when_a_newer_version_would_do` |  |  | Too old only when a newer version would do. |
| `test_dependencies.py` | `test_environment_needs_update` |  |  | Environment needs update. |
| `test_dependencies.py` | `test_above_cap_only_when_the_upper_bound_leaves_it_out` |  |  | Above cap only when the upper bound leaves it out. |
| `test_dependencies.py` | `test_capped_names_the_apps_whose_cap_leaves_the_latest_out` |  |  | Capped names the apps whose cap leaves the latest out. |
| `test_fixes.py` | `test_nothing_broken_needs_no_fix` |  |  | Nothing broken needs no fix. |
| `test_fixes.py` | `test_missing_and_outdated_packages_go_into_their_own_venv` |  |  | Missing and outdated packages go into their own venv. |
| `test_fixes.py` | `test_a_fix_the_app_does_not_accept_is_not_for_fix` |  |  | A vulnerability fixed only in a release above the app's specifier: pip cannot meet both (owner, 20-11-2026: "paramiko>=3.4,<5,>=5.0.0", no version found), so Fix leaves it and the card says the app comes first. |
| `test_fixes.py` | `test_a_package_an_installed_program_carries_is_no_step_and_its_app_release_brings_it` |  |  | An installed Windows app carries its packages in its program: no pip reaches them, a release of the app does. |
| `test_fixes.py` | `test_a_missing_tool_an_installed_app_needs_comes_from_winget_or_the_manual` |  |  | Fix installs a required tool with winget when the catalog names its package; else the app's manual says how. |
| `test_fixes.py` | `test_optional_tools_and_tools_of_apps_not_installed_stay_out` |  |  | Optional tools and tools of apps not installed stay out. |
| `test_fixes.py` | `test_an_empty_plan_is_false` |  |  | An empty plan is false. |
| `test_fixes.py` | `test_chosen_keeps_the_checked_packages` |  |  | Chosen keeps the checked packages. |
| `test_fixes.py` | `test_move_cap_runs_the_checkouts_tool_for_a_package_above_a_cap` |  |  | Move cap (owner, 04-12-2026): the checkout's tools/move_requirement.py, when a cap leaves the release out. |
| `test_fixes.py` | `test_the_hourly_check_says_what_needs_the_user` |  |  | The note of the hourly check (core's hourly.py): a line each, and a click opens the window, with Fix when Fix can help. |
| `test_pins.py` | `test_the_pinned_files_of_the_emulator_managers` |  |  | The pinned files of the emulator managers. |
| `test_pins.py` | `test_the_nightly_asset_is_the_one_install_takes` |  |  | The zip the Windows manager installs: the same pattern as its emulator.py's. |
| `test_pins.py` | `test_a_nightly_install_cannot_take` |  |  | A nightly install cannot take. |
| `test_pins.py` | `test_a_card_in_step_and_one_that_moved` |  |  | A card in step and one that moved. |
| `test_pins.py` | `test_a_card_that_could_not_be_asked_and_an_app_the_checkout_lacks` |  |  | A card that could not be asked and an app the checkout lacks. |
| `test_pins.py` | `test_the_webcam_apps_pin_is_read_from_its_file` |  |  | The webcam apps pin is read from its file. |
| `test_pins.py` | `test_webcam_firmware` |  |  | The file at the pinned commit, and the same file on the default branch: changed or gone there is a row. |
| `test_pins.py` | `test_the_other_pins_are_read_from_the_apps` |  |  | The other pins are read from the apps. |
| `test_pins.py` | `test_helixsr` |  |  | Helixsr. |
| `test_pins.py` | `test_ffmpeg` |  |  | Ffmpeg. |
| `test_pins.py` | `test_speedtest` |  |  | Speedtest. |
| `test_pins.py` | `test_the_speedtest_card_updates_it_here` |  |  | Owner, 01-01-2027: a newer speedtest can be updated from its card. |
| `test_pins.py` | `test_the_cards_name_the_suites_apps` |  |  | The cards name the suites apps. |
| `test_pins.py` | `test_the_reminder_names_what_moved_once` |  |  | The reminder names what moved once. |
| `test_system.py` | `test_every_source_with_its_updates_and_its_step` |  |  | Every source with its updates and its step. |
| `test_system.py` | `test_everything_current` |  |  | Everything current. |
| `test_system.py` | `test_a_venv_left_on_an_older_python_says_so` |  |  | A newer Python replaced the venv's base: the venv runs it without the packages it had for the older. |
| `test_system.py` | `test_sources_this_machine_lacks_are_left_out` |  |  | Sources this machine lacks are left out. |
| `test_system.py` | `test_a_source_that_fails_says_why_and_offers_nothing` |  |  | A source that fails says why and offers nothing. |
| `test_system.py` | `test_the_parsers_keep_to_what_the_tools_print` |  |  | The parsers keep to what the tools print. |
| `test_system.py` | `test_major_versions_are_named` |  |  | Major versions are named. |
| `test_system.py` | `test_every_source_says_what_update_does` |  |  | Every source says what update does. |
| `test_system.py` | `test_winget_lists_the_suites_upgrades_and_upgrades_those` |  |  | winget answers in English whatever Windows' language, so its table reads the same everywhere. |
| `test_system.py` | `test_the_suites_packages_come_from_the_catalog_and_the_development_chapter` |  |  | The suites packages come from the catalog and the development chapter. |
| `test_system.py` | `test_winget_without_upgrades_or_packages` |  |  | Nothing to upgrade, or no package winget knows (its own exit code for that): a current card, no step. |
| `test_system.py` | `test_winget_that_fails_says_why` |  |  | Winget that fails says why. |
| `test_upstreams.py` | `test_the_catalog_is_in_sync_with_the_apps` |  |  | The apps' names and launchers are the portal's: dev\deps\run.ps1 --sync-upstreams fixes this. |
| `test_upstreams.py` | `test_every_emulator_app_is_listed` |  |  | Every app with an emulator.py has its card, with its pins read from that file (owner, 28-11-2026). |
| `test_upstreams.py` | `test_a_new_pin_makes_the_catalog_stale` |  |  | A new pin makes the catalog stale. |
| `test_upstreams.py` | `test_a_constant_made_of_a_slice_is_read` |  |  | RPCS3's ASSET names its commit by the first eight characters (COMMIT[:8]); a slice not by numbers is left out. |
| `test_upstreams.py` | `test_the_synced_catalog_is_written_with_lf` |  |  | On Windows too: every text file is LF (the suite's text rule). |
| `test_upstreams.py` | `test_newer_by_version_build_and_date` |  |  | Newer by version build and date. |
| `test_upstreams.py` | `test_a_newer_build_offers_move_pin_and_fix_never_moves_it` |  |  | Move pin (owner, 03-12-2026): the checkout's tools/move_pin.py for that emulator, on a card of its own. |
| `test_upstreams.py` | `test_move_pin_is_offered_for_every_emulator_the_tool_knows` |  |  | The ids Move pin is offered for are the ones tools/move_pin.py takes, and every emulator's card has one. |
| `test_upstreams.py` | `test_an_emulator_card_compares_the_pin_with_github` |  |  | An emulator card compares the pin with github. |
| `test_upstreams.py` | `test_a_card_shows_both_kinds_of_release_where_the_emulator_has_both` |  |  | Owner, 03-12-2026: always both, the latest stable release and the latest build or nightly. |
| `test_upstreams.py` | `test_the_suites_firmware_is_listed_with_its_apps` |  |  | The DualSense's firmware with Win Controller Manager, the consoles' with Win PS Remote Play. |
| `test_upstreams.py` | `test_gh_is_asked_for_its_token_once` |  |  | The cards are asked at the same time: the first one asks gh, the others wait for its answer. |
| `test_upstreams.py` | `test_the_reminder_names_a_newer_build_once` |  |  | The reminder names a newer build once. |
| `test_upstreams.py` | `test_a_renamed_app_makes_the_catalog_stale` |  |  | A renamed app makes the catalog stale. |
| `test_upstreams.py` | `test_sonys_firmware_is_news_once` |  |  | The first look learns the versions; a later one names what changed; the one after says nothing again. |
| `test_upstreams.py` | `test_the_ps4_list_is_read_by_its_one_attribute` |  |  | The ps4 list is read by its one attribute. |
| `test_upstreams.py` | `test_the_system_software_pages_give_their_newest_version` |  |  | The PS5's and the Portal's pages: the first version a person reads, not the site's own numbers. |
| `test_upstreams.py` | `test_every_card_links_to_sonys_pages` |  |  | Every card links to sonys pages. |
| `test_upstreams.py` | `test_every_emulator_card_links_to_its_project_on_github` |  |  | Owner, 28-11-2026: the GitHub link on each emulator's card, also when GitHub could not be asked. |
| `test_upstreams.py` | `test_the_info_says_which_build_the_app_installs` |  |  | shadPS4 Manager installs the newest nightly, the other managers the build they were tested with. |
| `test_window.py` | `test_window_displays_package_and_tool_results` |  |  | Window displays package and tool results. |
| `test_window.py` | `test_a_path_in_the_home_folder_shows_no_user_name` |  |  | No user name on screen (workspace rule 52): a path in the home folder starts with %USERPROFILE%. |
| `test_window.py` | `test_missing_package_in_an_app_environment_is_reported` |  |  | Missing package in an app environment is reported. |
| `test_window.py` | `test_tools_that_need_root_say_so` |  |  | Tools that need root say so. |
| `test_window.py` | `test_about_popup_describes_the_purpose` |  |  | About popup describes the purpose. |
| `test_window.py` | `test_cve_marks` |  |  | Cve marks. |
| `test_window.py` | `test_missing_tools_advise_what_they_are_needed_for` |  |  | Missing tools advise what they are needed for. |
| `test_window.py` | `test_a_tool_the_tour_needs_names_it_and_links_its_page` |  |  | Owner, 13-12-2026: recording the Portal Tour needs the speech engine, so Dependencies marks it missing. |
| `test_window.py` | `test_needs_update_when_an_app_wants_newer_or_a_release_fixes_a_vulnerability` |  |  | Needs update when an app wants newer or a release fixes a vulnerability. |
| `test_window.py` | `test_fix_is_off_until_there_is_something_to_fix` |  |  | Fix is off until there is something to fix. |
| `test_window.py` | `test_fix_with_only_a_tool_to_install_by_hand_stays_off` |  |  | Fix with only a tool to install by hand stays off. |
| `test_window.py` | `test_fix_asks_with_every_command_and_no_changes_nothing` |  |  | Fix asks with every command and no changes nothing. |
| `test_window.py` | `test_fix_offered_at_once_with_fix` |  |  | --fix: Fix asks as soon as the check is done, once. |
| `test_window.py` | `test_the_question_names_every_command_and_what_fix_leaves` |  |  | The question names every command and what fix leaves. |
| `test_window.py` | `test_the_fix_dialog_runs_the_steps_and_stops_at_a_failure` |  |  | The fix dialog runs the steps and stops at a failure. |
| `test_window.py` | `test_the_machines_updates_have_a_card_each` |  |  | Every update on the machine is shown (09-11-2026: the hourly notice named updates the window did not). |
| `test_window.py` | `test_each_card_shows_as_soon_as_its_own_job_is_done` |  |  | A slow source holds back only its own card; the cards keep the jobs' order. |
| `test_window.py` | `test_fix_checks_again_as_soon_as_its_steps_are_over` |  |  | The cards show what an Update did while its dialog is still open; Fix is back once it closes. |
| `test_window.py` | `test_a_missing_tool_winget_has_is_for_fix` |  |  | A missing tool winget has is for fix. |
| `test_window.py` | `test_a_machine_source_up_to_date_or_failed_has_no_update` |  |  | A machine source up to date or failed has no update. |
| `test_window.py` | `test_a_cards_update_asks_for_its_own_step_alone` |  |  | A cards update asks for its own step alone. |
| `test_window.py` | `test_fix_offered_for_the_machines_updates_alone` |  |  | --fix with only the machine's updates to install: the question comes once both checks are done. |
| `test_window.py` | `test_the_firmware_has_a_section_of_its_own` |  |  | The firmware has a section of its own. |
| `test_window.py` | `test_an_emulator_cards_move_pin_asks_for_its_own_step_alone` |  |  | An emulator cards move pin asks for its own step alone. |
| `test_window.py` | `test_the_emulators_have_a_section_of_their_own` |  |  | The emulators have a section of their own. |
| `test_window.py` | `test_a_cards_links_are_on_the_card_and_open_in_the_browser` |  |  | Owner, 28-11-2026: every link clickable, Sony's pages and GitHub on the card itself. |
| `test_window.py` | `test_the_question_has_a_checkbox_per_package` |  |  | Only what stays checked is updated (owner, 19-11-2026: "no checkmark, no update/install"). |
| `test_window.py` | `test_the_question_names_a_steps_packages_below_it` |  |  | The question names a steps packages below it. |
| `test_window.py` | `test_a_cards_update_installs_the_checked_packages_alone` |  |  | A cards update installs the checked packages alone. |
| `test_window.py` | `test_a_package_above_a_cap_offers_move_cap_and_fix_never_moves_it` |  |  | Move cap (owner, 04-12-2026): as an emulator card's Move pin, on the card of a package whose latest release an app's cap leaves out. |

## dev/improvements

40 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_formatting.py` | `test_a_format_is_markdown_both_ways` |  |  | A format is markdown both ways. |
| `test_formatting.py` | `test_a_sign_that_is_only_a_sign_stays` |  |  | A sign that is only a sign stays. |
| `test_formatting.py` | `test_a_space_at_the_edge_stays_outside_the_signs` |  |  | A space at the edge stays outside the signs. |
| `test_main_window.py` | `test_the_app_reads_its_own_issues` |  |  | The app reads its own issues. |
| `test_main_window.py` | `test_the_pills_count_and_the_window_opens_on_the_open_issues` |  |  | The pills count and the window opens on the open issues. |
| `test_main_window.py` | `test_the_other_lists_have_only_the_apps_with_something_in_them` |  |  | The other lists have only the apps with something in them. |
| `test_main_window.py` | `test_closing_an_issue_asks_first` |  |  | Closing an issue asks first. |
| `test_main_window.py` | `test_opening_an_issue_again_does_not_ask` |  |  | Opening an issue again does not ask. |
| `test_main_window.py` | `test_checking_an_issue_moves_it_to_done_and_unchecking_brings_it_back` |  |  | Checking an issue moves it to done and unchecking brings it back. |
| `test_main_window.py` | `test_an_empty_list_says_so` |  |  | An empty list says so. |
| `test_main_window.py` | `test_add_issue_opens_a_window_for_the_chosen_app` |  |  | Add issue opens a window for the chosen app. |
| `test_main_window.py` | `test_enter_saves_a_new_issue_and_shift_enter_starts_a_line` |  |  | Enter saves a new issue and shift enter starts a line. |
| `test_main_window.py` | `test_a_new_issue_for_another_app_is_shown_from_every_list` |  |  | A new issue for another app is shown from every list. |
| `test_main_window.py` | `test_close_adds_nothing` |  |  | Close adds nothing. |
| `test_main_window.py` | `test_a_new_issue_that_cannot_be_saved_stays_in_its_window` |  |  | A new issue that cannot be saved stays in its window. |
| `test_main_window.py` | `test_strikethrough_covers_the_whole_issue_or_the_chosen_words` |  |  | Strikethrough covers the whole issue or the chosen words. |
| `test_main_window.py` | `test_the_menu_formats_and_marks_as_done` |  |  | The menu formats and marks as done. |
| `test_main_window.py` | `test_the_open_issues_show_their_priority_and_the_other_lists_do_not` |  |  | The open issues show their priority and the other lists do not. |
| `test_main_window.py` | `test_dragging_an_issue_by_its_dots_changes_its_priority` |  |  | Dragging an issue by its dots changes its priority. |
| `test_main_window.py` | `test_esc_stops_a_drag` |  |  | Esc stops a drag. |
| `test_main_window.py` | `test_a_click_on_the_dots_moves_nothing` |  |  | A click on the dots moves nothing. |
| `test_main_window.py` | `test_the_menu_moves_an_issue` |  |  | The menu moves an issue. |
| `test_main_window.py` | `test_an_issue_is_edited_in_place` |  |  | An issue is edited in place. |
| `test_main_window.py` | `test_an_edit_is_saved_when_the_window_goes_on` |  |  | An edit is saved when the window goes on. |
| `test_main_window.py` | `test_a_note_opens_and_is_changed` |  |  | A note opens and is changed. |
| `test_main_window.py` | `test_an_issue_without_a_note_opens_to_type_one` |  |  | An issue without a note opens to type one. |
| `test_main_window.py` | `test_delete_asks_first` |  |  | Delete asks first. |
| `test_main_window.py` | `test_an_issue_deleted_elsewhere_says_so` |  |  | An issue deleted elsewhere says so. |
| `test_main_window.py` | `test_a_missing_file_says_so_and_refresh_reads_it_again` |  |  | A missing file says so and refresh reads it again. |
| `test_main_window.py` | `test_every_row_of_the_suites_own_issues_is_shown` |  |  | Every row of the suites own issues is shown. |
| `test_store.py` | `test_each_issue_is_in_one_list` |  |  | Each issue is in one list. |
| `test_store.py` | `test_writing_leaves_the_empty_values_out_and_no_other_file` |  |  | Writing leaves the empty values out and no other file. |
| `test_store.py` | `test_a_new_issue_takes_the_next_number_and_no_number_comes_back` |  |  | A new issue takes the next number and no number comes back. |
| `test_store.py` | `test_done_keeps_the_date_and_an_issue_to_copy_opens_as_one_to_copy` |  |  | Done keeps the date and an issue to copy opens as one to copy. |
| `test_store.py` | `test_moving_an_issue_leaves_the_other_lists_in_their_places` |  |  | Moving an issue leaves the other lists in their places. |
| `test_store.py` | `test_a_change_made_elsewhere_stays` |  |  | A change made elsewhere stays. |
| `test_store.py` | `test_an_issue_deleted_elsewhere_is_gone` |  |  | An issue deleted elsewhere is gone. |
| `test_store.py` | `test_a_file_that_holds_no_issues_is_a_value_error` |  |  | A file that holds no issues is a value error. |
| `test_store.py` | `test_the_suites_own_issues` |  |  | Each number once and below the next one, each app once, and a text in every issue. |
| `test_store.py` | `test_the_file_keeps_lf_on_windows` |  |  | The file keeps lf on windows. |

## dev/itests

13 tests in 1 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_runner.py` | `test_discovery_takes_the_powershell_scripts` |  |  | Discovery takes the powershell scripts. |
| `test_runner.py` | `test_a_script_runs_with_windows_powershell` |  |  | A script runs with windows powershell. |
| `test_runner.py` | `test_the_suites_tests_are_in_its_tools` |  |  | The suites tests are in its tools. |
| `test_runner.py` | `test_runner_executes_selected_tests_in_order_and_continues_after_failure` |  |  | Runner executes selected tests in order and continues after failure. |
| `test_runner.py` | `test_runner_rejects_other_scripts_and_scripts_outside_the_tests_folder` |  |  | Runner rejects other scripts and scripts outside the tests folder. |
| `test_runner.py` | `test_window_lists_the_suites_tests` |  |  | Window lists the suites tests. |
| `test_runner.py` | `test_window_on_the_real_checkout_lists_the_suites_installer_tests` |  |  | Window on the real checkout lists the suites installer tests. |
| `test_runner.py` | `test_a_checkout_without_tests_says_so` |  |  | A checkout without tests says so. |
| `test_runner.py` | `test_window_shows_green_check_and_red_cross_at_row_end` |  |  | Window shows green check and red cross at row end. |
| `test_runner.py` | `test_window_keeps_previous_results_when_another_test_starts` |  |  | Window keeps previous results when another test starts. |
| `test_runner.py` | `test_cancel_stops_the_current_test_and_skips_queued_tests` |  |  | Cancel stops the current test and skips queued tests. |
| `test_runner.py` | `test_the_app_starts_from_its_run_ps1` |  |  | The app starts from its run ps1. |
| `test_runner.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |

## dev/nrt

156 tests in 5 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_command_line.py` | `test_plain_drops_colours_and_progress_returns` |  |  | Plain drops colours and progress returns. |
| `test_command_line.py` | `test_the_commands_a_step_shows` |  |  | Retract's block: its commands without the comments; a # inside quotes is part of the command. |
| `test_command_line.py` | `test_commands_offered_go_on_the_line_not_run` |  |  | Commands offered go on the line not run. |
| `test_command_line.py` | `test_the_board_checks_go_to_a_terminal` |  |  | check-release.ps1 keeps the portal running until you close it, which the line cannot wait for. |
| `test_command_line.py` | `test_without_bash_it_says_so` |  |  | Without bash it says so. |
| `test_command_line.py` | `test_runs_in_the_checkout_and_streams_the_output` |  |  | Runs in the checkout and streams the output. |
| `test_command_line.py` | `test_cd_carries_over_and_a_failure_shows_its_code` |  |  | Cd carries over and a failure shows its code. |
| `test_command_line.py` | `test_nothing_waits_for_input` |  |  | Input is closed and git asks nothing: a read ends at once, git commit without -m names the way out. |
| `test_command_line.py` | `test_stop_interrupts_the_command_and_what_it_started` |  |  | Ctrl+C ends the command; a job it started in the background (which ignores Ctrl+C in a script) ends too. |
| `test_command_line.py` | `test_closing_the_window_ends_a_running_command` |  |  | shutdown() with a command still running: nothing raises, and the command has ended. |
| `test_command_line.py` | `test_clear_empties_the_output` |  |  | Clear empties the output. |
| `test_command_line.py` | `test_history_with_up_and_down_kept_in_the_settings` |  |  | History with up and down kept in the settings. |
| `test_command_line.py` | `test_run_now_runs_a_button_command` |  |  | The window's git buttons: their command runs as if typed (in the history too), not while another runs; how it ended is kept, so a commit's message goes only when it passed. |
| `test_command_line.py` | `test_every_command_and_its_output_are_logged` |  |  | Every command and its output are logged. |
| `test_command_line.py` | `test_the_logs_of_before_are_deleted` |  |  | Commit starts a new log (owner, 15-12-2026): every command log goes, and no other file. |
| `test_flow.py` | `test_the_release_runs_on_github_through_release_yml` |  |  | The release runs on github through release yml. |
| `test_flow.py` | `test_the_release_holds_the_changed_app_and_its_portal` |  |  | The release holds the changed app and its portal. |
| `test_flow.py` | `test_nothing_changed_nothing_to_release` |  |  | Nothing changed nothing to release. |
| `test_flow.py` | `test_a_portal_bump_with_nothing_else_is_nothing_to_release` |  |  | Only the version and its Release entry moved since the tags (owner, 15-11-2026: Bump wrote portal 21.0.2 while 21.0.1 waited for its device test, and Start released it, a second portal of the same apps). |
| `test_flow.py` | `test_a_version_copy_that_moved_with_something_else_still_counts` |  |  | A version copy that moved with something else still counts. |
| `test_flow.py` | `test_a_withdrawal_entry_is_no_release_of_the_app` |  |  | Retract writes a Withdrawn: entry in the app's CHANGELOG: the app ships nothing new, its portal does. |
| `test_flow.py` | `test_start_writes_the_release_as_steps_one_and_two_would` |  |  | Start writes the release as steps one and two would. |
| `test_flow.py` | `test_a_typed_version_overrides_the_suggestion` |  |  | A typed version overrides the suggestion. |
| `test_flow.py` | `test_a_portal_typed_too_low_gets_what_ci_asks` |  |  | A portal typed too low gets what ci asks. |
| `test_flow.py` | `test_wrong_versions_are_refused_before_anything_is_written` |  |  | Wrong versions are refused before anything is written. |
| `test_flow.py` | `test_start_needs_a_clean_tree_at_the_last_push` |  |  | Start needs a clean tree at the last push. |
| `test_flow.py` | `test_the_one_command_commits_pushes_and_starts_the_workflow` |  |  | The one command commits pushes and starts the workflow. |
| `test_flow.py` | `test_the_run_is_followed_stopped_and_resumed` |  |  | The run is followed stopped and resumed. |
| `test_flow.py` | `test_the_device_test_and_publish_work_on_the_portals_draft` |  |  | The device test and publish work on the portals draft. |
| `test_flow.py` | `test_a_release_commit_whose_push_stopped_is_pushed_and_started` |  |  | A release commit whose push stopped is pushed and started. |
| `test_flow.py` | `test_the_window_opens_on_the_nexus_release` |  |  | The window opens on the nexus release. |
| `test_flow.py` | `test_the_suite_field_has_room_before_its_text_and_only_it` |  |  | The suite field has room before its text and only it. |
| `test_flow.py` | `test_start_writes_the_release_and_runs_the_one_command` |  |  | Start writes the release and runs the one command. |
| `test_flow.py` | `test_start_fetches_the_tags_and_main_first_and_goes_on` |  |  | A portal is tagged on GitHub when it is published, and a release pins on main after it: neither is here until fetched (owner, 31-10-2026: Release 6.2.0 again after 6.2.0 was out; the Pin ... |
| `test_flow.py` | `test_fetch_tags_names_a_tag_here_that_git_will_not_move` |  |  | A tag here on another commit than GitHub's: git refuses to move it ("would clobber existing tag"), and the message says which tag and what to do (owner, 03-11-2026: Start only said the fetch failed). |
| `test_flow.py` | `test_start_shows_why_the_fetch_failed` |  |  | Start shows why the fetch failed. |
| `test_flow.py` | `test_catch_up_brings_in_mains_commits_under_this_checkouts` |  |  | Catch up brings in mains commits under this checkouts. |
| `test_flow.py` | `test_a_version_only_offered_follows_the_next_offer` |  |  | After the tags are read again the table offers anew; what the owner typed stays (owner, 31-10-2026: the old offer 5.3.0 stayed as if typed, and Start refused it). |
| `test_flow.py` | `test_changes_not_committed_make_commit_the_step_to_do` |  |  | The steps in their order (owner, 30-10-2026: "exactly what has to be done in their logical sequence"): with changes in the tree, step 2 Commit is the one lit, and Start waits. |
| `test_flow.py` | `test_the_step_to_do_follows_the_release` |  |  | Every step in turn: pull, commit, push, CI, Start, the run, the device test and Publish, the pin commit. |
| `test_flow.py` | `test_a_failed_release_gets_its_fix_then_starts_again_on_it` |  |  | CI failed on the release commit (30-10-2026): the release is written and pushed, so its fix goes through Commit, Push and CI, then the run starts again on it; Start never writes it a second time. |
| `test_flow.py` | `test_a_failed_release_run_lasts_with_fixes_on_top` |  |  | A failed release run lasts with fixes on top. |
| `test_flow.py` | `test_failed_ci_runs_again` |  |  | CI failed for GitHub's own trouble (30-10-2026, Actions degraded): step 4 lights Run CI again, which starts the failed CI runs of HEAD again; a passed one and another commit's are left alone. |
| `test_flow.py` | `test_ci_state_reads_the_ci_runs_of_the_commit` |  |  | Ci state reads the ci runs of the commit. |
| `test_flow.py` | `test_the_release_run_lasts_until_other_work_is_committed` |  |  | The release run lasts until other work is committed. |
| `test_flow.py` | `test_a_release_with_a_draft_to_test_lasts_with_other_work_on_top` |  |  | Other work pushed before a portal draft's device test (owner, 04-11-2026): the release lasts until the draft is published or Not OK, so Start never replaces it. |
| `test_flow.py` | `test_a_portal_version_raised_after_a_published_release_is_the_next_release` |  |  | The portal's version raised in a commit after its release was published (owner, 07-11-2026: NRT showed the release on GitHub done and offered the device test of win-portal-v10.1.0, a draft no run had built): the run's own portal is out, so that release is over and Start new release is next; the draft is read at the run's commit. |
| `test_flow.py` | `test_a_push_git_has_not_fetched_lights_the_pull` |  |  | The release's Pin ... |
| `test_flow.py` | `test_the_device_test_and_publish` |  |  | The device test and publish. |
| `test_flow.py` | `test_the_portal_choice_holds_only_the_drafts` |  |  | A tag published since the choice was filled leaves it (owner, 05-11-2026: the choice stayed on portal-v15.2.0, so Publish published it again): only the draft is left. |
| `test_flow.py` | `test_not_ok_is_the_runs_and_a_fix_goes_on_from_commit` |  |  | Not ok is the runs and a fix goes on from commit. |
| `test_flow.py` | `test_commit_offers_the_portal_bump_when_apps_toml_changed` |  |  | apps.toml changed since the last portal release (an app added): the commit's manifest check would refuse the commit, so Commit offers the portal bump (owner, 02-11-2026) and writes it with its CHANGELOG entry on a yes; on a no nothing is committed and the output says why. |
| `test_flow.py` | `test_commit_starts_a_new_log` |  |  | Commit starts a new log. |
| `test_flow.py` | `test_a_commit_that_fails_says_so_and_nrt_keeps_running` |  |  | An error in Commit (30-11-2026: an apps.toml that did not read ended NRT on SIGABRT) commits nothing, and the Commands tab says the commit failed. |
| `test_flow.py` | `test_the_step_being_done_says_a_command_runs` |  |  | While its command runs (owner, 05-11-2026: Push stayed lit for its two minutes of CI's jobs, which read as "push again"), the step to do has a teal edge and says what runs, and its pill rests. |
| `test_flow.py` | `test_a_run_asked_to_run_again_is_not_asked_twice` |  |  | A run asked to run again is not asked twice. |
| `test_flow.py` | `test_why_a_push_ended_badly` |  |  | Why a push ended badly. |
| `test_flow.py` | `test_a_failed_push_stays_on_its_step` |  |  | A failed push stays on its step. |
| `test_flow.py` | `test_a_push_github_has_no_runs_of_yet_shows_no_old_failure` |  |  | Right after a push, GitHub's newest runs are the commit's before: one that failed showed this push as failed until GitHub had started its runs (owner, 15-11-2026). |
| `test_flow.py` | `test_the_portal_video_check` |  |  | tools/portal_tour.py --check: "" when the video is current or the suite has none, else why it waits. |
| `test_flow.py` | `test_the_website_check` |  |  | Nexus Website's --check: "" when the website is up to date or the suite has no website app, else its lines. |
| `test_flow.py` | `test_githubs_time_of_a_release_is_its_ci_before_start_and_from_its_commit_to_the_end_of_its_run` |  |  | Two releases in the checkout, each a commit on top of the one CI passed on; a failed run and a run on a tag are no releases; what the owner waited between CI and Start is not counted. |
| `test_flow.py` | `test_a_release_that_still_runs_counts_the_time_so_far_and_a_first_release_has_no_deviation` |  |  | A release that still runs counts the time so far and a first release has no deviation. |
| `test_flow.py` | `test_times_and_deviations_in_words` |  |  | Times and deviations in words. |
| `test_flow.py` | `test_the_clock_runs_from_the_first_step_to_finished_and_stands_still_at_the_device_test_only` |  |  | Owner, 15-12-2026: "Timer should ONLY! |
| `test_flow.py` | `test_only_a_commit_or_a_push_starts_the_clock` |  |  | The owner, 15-12-2026: the recording of the portal video started the clock before Commit was pressed. |
| `test_flow.py` | `test_a_push_with_nothing_to_release_ends_the_clock_once_github_is_done` |  |  | 15-12-2026: a push of development files only. |
| `test_flow.py` | `test_the_clock_does_not_mix_this_computers_clock_with_githubs` |  |  | 15-12-2026: the end came from GitHub's clock, 25 s behind this computer's, and the release showed 25 s short. |
| `test_flow.py` | `test_starting_the_release_does_not_start_the_clock_anew` |  |  | 15-12-2026: ten minutes into a release the header showed one. |
| `test_flow.py` | `test_the_page_shows_the_previous_release_the_current_one_and_the_deviation` |  |  | Owner, 20-11-2026: opened for a new release, what is out is the Previous release, with GitHub's own time (its CI and its release run) while this tool did not time it; the Current release is a dash until its first step is pressed, then counts; the deviation and its banner are the current one against the previous, only when both were measured here (owner, 15-12-2026: GitHub's own time leaves out this computer and the waiting). |
| `test_flow.py` | `test_a_push_with_nothing_to_release_is_not_compared` |  |  | Its time shows, and it is no release: nothing is written down and the deviation is a dash. |
| `test_flow.py` | `test_a_clock_left_running_is_kept_and_one_that_ended_or_is_old_is_not` |  |  | A clock left running is kept and one that ended or is old is not. |
| `test_flow.py` | `test_the_times_are_read_through_the_windows_source` |  |  | The build indicator asks with each look (check_times): the source runs off the GUI thread and its answer fills the boxes; a source that cannot reach GitHub leaves them as they were. |
| `test_flow.py` | `test_the_time_boxes_are_in_the_header_as_wide_as_its_pills` |  |  | Owner, 11-12-2026: Previous release, Current release and Deviation on the header's row, after its pills. |
| `test_flow.py` | `test_the_steps_are_numbered_pills` |  |  | Owner, 11-12-2026: "Just pills for the steps", in rows of five; no titles and no lines beside them. |
| `test_flow.py` | `test_the_ticker_is_a_box_under_the_pills_with_every_run_and_its_jobs` |  |  | Owner, 11-12-2026: GitHub's runs at the bottom of the release tab, over its width, where they were one line under the header with the jobs in its tooltip. |
| `test_flow.py` | `test_the_tickers_text_is_copied_and_a_click_opens_nothing` |  |  | Owner, 15-12-2026: a click opened GitHub, so the text of the box could not be copied. |
| `test_flow.py` | `test_start_follows_by_itself_when_this_window_saw_ci_pass` |  |  | Owner, 20-11-2026: "If CI passes in NRT we autostart". |
| `test_flow.py` | `test_start_does_not_follow_by_itself_when_the_settings_say_so_or_another_commit_waited` |  |  | Start does not follow by itself when the settings say so or another commit waited. |
| `test_flow.py` | `test_finished_is_green_only_while_nothing_runs_on_github` |  |  | Owner, 28-12-2026: the last pill, Open run, was lit during a release, which looked finished. |
| `test_flow.py` | `test_the_last_step_waits_until_github_runs_nothing_more` |  |  | Owner, 20-11-2026: step 9 had its check while the wiki still ran on GitHub, git pull could be pressed while jobs still ran, and the tool said finished while git pull was still to press. |
| `test_flow.py` | `test_the_step_that_runs_is_blue_all_over` |  |  | Owner, 30-12-2026: the whole pill of the step that runs now is blue, one at a time, until Finished, which stays gray and then green. |
| `test_flow.py` | `test_refresh_shows_a_file_changed_after_the_last_look` |  |  | What git said is kept for one look only: a changed file shows at the next Refresh. |
| `test_flow.py` | `test_a_checkout_that_cannot_be_read_in_the_thread_is_read_by_the_window` |  |  | A checkout that cannot be read in the thread is read by the window. |
| `test_main.py` | `test_an_uncaught_error_is_shown_without_the_user_name` |  |  | An uncaught error is shown without the user name. |
| `test_main.py` | `test_an_error_while_the_box_shows_opens_no_second_box` |  |  | An error while the box shows opens no second box. |
| `test_main_window.py` | `test_every_widget_keeps_qts_window_method` |  |  | An attribute named window on a widget hides QWidget.window(), which the suite's tooltip calls on the widget it is shown for: hovering the build indicator stopped the app that way. |
| `test_main_window.py` | `test_the_tray_icon_notifies` |  |  | A notification comes from the tray icon (owner, 28-10-2026). |
| `test_main_window.py` | `test_tooltip_over_the_build_indicator` |  |  | Tooltip over the build indicator. |
| `test_main_window.py` | `test_the_header_is_a_row_of_pills` |  |  | Refresh, GitHub's build, its API requests left and GitHub status: pills as in the apps' headers, all as wide as the widest (owner, 20-10-2026). |
| `test_main_window.py` | `test_selection_is_a_teal_outline` |  |  | A selected cell and the focused input field: a rounded outline in Nexus's teal on a transparent background, not the desktop's solid highlight (rendered: the cell's middle keeps the table's own background). |
| `test_main_window.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |
| `test_main_window.py` | `test_the_settings_are_in_the_suite_s_folder` |  |  | %APPDATA%\bc250-windows-suite\nexus-release-tool.ini, as every app of the suite. |
| `test_main_window.py` | `test_one_output_tab` |  |  | Commands, the command line with its output, is the one output tab after the steps (owner, 01-11-2026: the Logs tab was mostly empty): what a step writes shows there under a line that names the step, and Commands opens when the step that wrote is the tab open (not for Remove suite, whose lines come while you click). |
| `test_main_window.py` | `test_a_step_offers_its_commands` |  |  | A step offers its commands. |
| `test_main_window.py` | `test_github_status_is_read_from_the_status_page` |  |  | Github status is read from the status page. |
| `test_main_window.py` | `test_github_status_is_a_pill_that_opens_the_status_page` |  |  | Green while GitHub is up, red while githubstatus.com reports a problem, gray while not known; a click opens https://www.githubstatus.com/ (owner, 19-10-2026). |
| `test_main_window.py` | `test_claude_usage_counts_each_answer_once` |  |  | Today's tokens and the last 5 hours' from Claude Code's transcripts, subagents' included; an answer of several parts counts once, Claude Code's own notes (<synthetic>) and other lines not at all. |
| `test_main_window.py` | `test_claude_usage_is_a_pill_that_opens_the_usage_page` |  |  | Claude today (the blue edge every neutral pill has, owner 26-10-2026), hidden without Claude Code; a click opens Claude's usage page. |
| `test_main_window.py` | `test_the_window_has_nexus_design` |  |  | A Nexus app, not a suite's (owner, 26-10-2026): create_app() puts Nexus's theme on the application (ink, silver, teal: nexus/docs/stylesheets/nexus.css), the widgets draw with it, and the icon is the Nexus drawing. |
| `test_main_window.py` | `test_the_icons_are_the_nexus_drawing` |  |  | The app's icon and its menu icon are the Nexus drawing at 512 and 128 px, square. |
| `test_main_window.py` | `test_remove_suite_runs_check_release_remove_on_the_board` |  |  | Remove suite (owner, 15-11-2026): check-release.ps1 remove in a terminal, on the board. |
| `test_main_window.py` | `test_remove_suite_with_the_box_ticked_leaves_nothing` |  |  | Remove suite left settings, history and results behind, and only a terminal could purge (owner, 13-12-2026, in the Bazzite suite): the box beside the button runs check-release.ps1 remove --purge. |
| `test_main_window.py` | `test_an_old_portal_video_holds_the_release` |  |  | An orange banner with Record while the wiki's Portal Tour is older than the portal, and Start new release off until it is recorded (owner, 15-11-2026). |
| `test_main_window.py` | `test_the_website_banner_holds_no_release` |  |  | An orange banner beside the video's while the website is behind, its reason in the tooltip (owner, 15-12-2026). |
| `test_main_window.py` | `test_a_long_transcript_is_read_a_line_at_a_time` |  |  | A session's transcript of over a gigabyte filled the machine's memory (30-12-2026). |
| `test_main_window.py` | `test_a_look_at_the_checkout_asks_each_question_once` |  |  | The window took 4 seconds to appear on Windows, and half of its git calls were repeats (owner, 31-12-2026). |
| `test_main_window.py` | `test_the_window_shows_before_the_checkout_is_read` |  |  | The window shows before the checkout is read. |
| `test_plan.py` | `test_a_suites_tags_carry_its_prefix` |  |  | The suite's TAG_PREFIX starts its tags: the apps' and the portal's, never core's; a tag without it is not the suite's. |
| `test_plan.py` | `test_units` |  |  | Units. |
| `test_plan.py` | `test_versions` |  |  | Versions. |
| `test_plan.py` | `test_set_version_changes_a_copy_with_a_comment` |  |  | Set version changes a copy with a comment. |
| `test_plan.py` | `test_set_version_changes_every_copy_but_tests` |  |  | Set version changes every copy but tests. |
| `test_plan.py` | `test_amsterdam_time` |  |  | Amsterdam time. |
| `test_plan.py` | `test_changelog_entry` |  |  | Changelog entry. |
| `test_plan.py` | `test_applying_a_release_again_keeps_one_entry` |  |  | Apply after a check stopped the commit wrote "Release 1.3.0." a second time (owner, 28-10-2026): the same release replaces the newest entry, with the latest notes; another release, or another kind of entry, is added. |
| `test_plan.py` | `test_a_pushed_release_entry_stays` |  |  | The portal release replaced the "Release 3.2.0. |
| `test_plan.py` | `test_pin_and_portal` |  |  | Pin and portal. |
| `test_plan.py` | `test_ticker_shows_the_runs_of_the_push` |  |  | The ticker shows every run of the newest push, the running ones first. |
| `test_plan.py` | `test_a_pushed_head_without_a_run_is_looked_at_again_soon` |  |  | GitHub starts the CI of a push seconds after it (owner, 05-11-2026: CI ran on GitHub while the CI passes step said it had none, for 5 minutes): while the pushed HEAD has no run, the next look is in 10 s, not 5 minutes. |
| `test_plan.py` | `test_a_run_that_finishes_is_told_about` |  |  | A run seen running that finishes gives a desktop notification, which names it. |
| `test_plan.py` | `test_git_button_commands` |  |  | Git button commands. |
| `test_plan.py` | `test_git_state` |  |  | Git state. |
| `test_plan.py` | `test_window_get_up_to_date_counts_what_the_remote_has` |  |  | Get up to date, the first step (owner, 28-10-2026: a push from the other machine only showed as a push that failed): its pill runs git pull, its line counts what the remote has that HEAD does not, and it is the step to do when GitHub's newest push on main is no commit here. |
| `test_plan.py` | `test_the_minimum_needs_no_second_bump_for_the_pins` |  |  | The owner's case of 17-10-2026: the push with the apps' releases carried the portal bump; the next push, with their checksums pinned, was offered 1.13.1 (a patch over the last push). |
| `test_plan.py` | `test_withdrawal` |  |  | Withdrawal. |
| `test_plan.py` | `test_needs_release_follows_what_ships` |  |  | Needs release follows what ships. |
| `test_plan.py` | `test_core_and_manual_changes_count_for_the_apps_that_ship_them` |  |  | Core and manual changes count for the apps that ship them. |
| `test_plan.py` | `test_core_bumped_with_its_change_needs_no_new_version` |  |  | Core went to a new version with its change (released with some apps), and another app's release still carries it: that version already holds the change, so core offers itself as it is, not a higher one. |
| `test_plan.py` | `test_a_tag_before_the_bump_is_reported` |  |  | A tag before the bump is reported. |
| `test_plan.py` | `test_window_warns_about_a_bad_tag` |  |  | Window warns about a bad tag. |
| `test_plan.py` | `test_build_state_of_the_latest_push` |  |  | Build state of the latest push. |
| `test_plan.py` | `test_jobs_and_the_step_each_is_at` |  |  | Jobs and the step each is at. |
| `test_plan.py` | `test_window_ticker_shows_the_jobs_of_the_runs` |  |  | Window ticker shows the jobs of the runs. |
| `test_plan.py` | `test_window_ticker_runs_a_failed_run_again` |  |  | Run again in the ticker (owner, 06-11-2026): shown while a run of the newest push failed, it starts that run's failed jobs again; a run canceled for a later one of its workflow does not count. |
| `test_plan.py` | `test_fetch_runs_sends_the_etag` |  |  | Fetch runs sends the etag. |
| `test_plan.py` | `test_fetch_runs_follows_a_full_page_with_the_rest_of_heads_runs` |  |  | A release of 26 apps started 26 Release runs and as many index runs on its commit, so the page of 30 ended on that commit and the CI runs under them were never seen: the CI passes step never lit (owner, 04-11-2026). |
| `test_plan.py` | `test_github_token_from_the_environment_or_a_gh_login` |  |  | Github token from the environment or a gh login. |
| `test_plan.py` | `test_token_warning` |  |  | Token warning. |
| `test_plan.py` | `test_github_token_asked_once_while_checks_overlap` |  |  | Github token asked once while checks overlap. |
| `test_plan.py` | `test_fetch_runs_signs_in_and_reports_the_limit` |  |  | Fetch runs signs in and reports the limit. |
| `test_plan.py` | `test_window_build_indicator_notifies_when_a_run_ends` |  |  | Window build indicator notifies when a run ends. |
| `test_plan.py` | `test_title_names_the_checkouts_commit_and_date` |  |  | No version: the tool is never released, so its header names the checkout's commit and its time. |
| `test_plan.py` | `test_window_withdraws` |  |  | Window withdraws. |
| `test_plan.py` | `test_the_kind_of_change_sets_the_level` |  |  | The kind of change sets the level. |
| `test_plan.py` | `test_an_added_entry_since_the_tag_asks_for_a_minor_release` |  |  | An added entry since the tag asks for a minor release. |
| `test_plan.py` | `test_counted_from_the_last_tag_not_a_bump_already_made` |  |  | VERSION bumped to 0.1.1 (not tagged) and then a feature: 0.2.0 from alpha-v0.1.0 comes first. |
| `test_plan.py` | `test_a_core_change_counts_for_the_apps_that_carry_it` |  |  | A core change counts for the apps that carry it. |
| `test_plan.py` | `test_a_first_release_is_offered_as_it_is` |  |  | A first release is offered as it is. |
| `test_plan.py` | `test_the_portal_counts_apps_toml_since_its_last_tag` |  |  | An app added to apps.toml and pushed before the portal release: the minimum (as check_manifest) and the suggestion both count it against the last portal tag, not the last push. |
| `test_plan.py` | `test_the_suites_names_and_icons` |  |  | The suite by its portal's name, with its portal's icon; the folder's name and no icon without them. |
| `test_plan.py` | `test_the_git_questions_are_asked_once_or_side_by_side` |  |  | load_units() reads the tags and the untracked files once, and asks each unit's two questions side by side; the window's step 1 reads its CHANGELOGs at the tags with one git cat-file (owner, 27-10-2026: the window was slow, some 20 ms per git process). |
| `test_plan.py` | `test_read_blobs_reads_each_file_or_none` |  |  | Read blobs reads each file or none. |
| `test_plan.py` | `test_git_answers_are_utf8_on_every_system` |  |  | git() reads git's output as UTF-8, whatever the locale: another encoding garbled a CHANGELOG's é and ×, so step 1 counted every entry of such a CHANGELOG as new since the tag. |
| `test_plan.py` | `test_git_takes_no_optional_locks` |  |  | git() runs with GIT_OPTIONAL_LOCKS=0: the build pill's poll runs git status, which took .git/index.lock to refresh the index, and a poll during the Commands tab's git add -A or git commit made that fail. |
| `test_plan.py` | `test_push_brings_in_what_github_has_first` |  |  | The release's Pin ... |

## dev/sounds

24 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_folders.py` | `test_the_play_folder_is_in_the_suites_folder_on_windows` |  |  | The play folder is in the suites folder on windows. |
| `test_folders.py` | `test_the_settings_go_in_the_suites_folder_on_windows` |  |  | The settings go in the suites folder on windows. |
| `test_main_window.py` | `test_the_icons_are_nexus_at_512_and_128_px` |  |  | The icons are nexus at 512 and 128 px. |
| `test_main_window.py` | `test_the_window_starts_on_the_tick_and_plays_nothing_until_asked` |  |  | The window starts on the tick and plays nothing until asked. |
| `test_main_window.py` | `test_a_preset_sets_the_sliders_and_plays` |  |  | A preset sets the sliders and plays. |
| `test_main_window.py` | `test_a_slider_let_go_renders_the_custom_sound_and_plays_it` |  |  | A slider let go renders the custom sound and plays it. |
| `test_main_window.py` | `test_the_try_buttons_play_when_the_focus_reaches_them_and_the_d_pad_moves_it` |  |  | The try buttons play when the focus reaches them and the d pad moves it. |
| `test_main_window.py` | `test_keep_awake_follows_the_box_and_is_remembered` |  |  | Keep awake follows the box and is remembered. |
| `test_main_window.py` | `test_the_sound_and_the_preset_are_remembered` |  |  | The sound and the preset are remembered. |
| `test_main_window.py` | `test_save_writes_the_wav_and_remembers_the_folder` |  |  | Save writes the wav and remembers the folder. |
| `test_main_window.py` | `test_without_an_output_the_window_says_so` |  |  | Without an output the window says so. |
| `test_main_window.py` | `test_the_wave_view_draws_without_frames_and_with_them` |  |  | The wave view draws without frames and with them. |
| `test_main_window.py` | `test_the_real_player_plays_a_file_of_its_own_per_sound_and_cleans_up` |  |  | QSoundEffect keeps a loaded file by its address: each render gets a file of its own, the one before goes. |
| `test_main_window.py` | `test_main_parses_version` |  |  | Main parses version. |
| `test_synth.py` | `test_every_preset_renders_to_its_length_with_its_peak_at_its_volume` |  |  | Every preset renders to its length with its peak at its volume. |
| `test_synth.py` | `test_the_tick_is_the_demos_tick` |  |  | The default: a 1200 Hz sine, 50 ms, dying off with exp(-40 t), its peak at 80 %. |
| `test_synth.py` | `test_the_lead_in_is_silence_then_the_sound` |  |  | The lead in is silence then the sound. |
| `test_synth.py` | `test_more_tones_follow_each_an_interval_higher` |  |  | Two tones a fifth apart: the second has about 1.5 times the zero crossings of the first. |
| `test_synth.py` | `test_a_sweep_changes_the_pitch_over_the_tone` |  |  | A sweep changes the pitch over the tone. |
| `test_synth.py` | `test_every_waveform_renders_and_noise_has_no_phase` |  |  | Every waveform renders and noise has no phase. |
| `test_synth.py` | `test_zero_volume_or_zero_decay_still_render` |  |  | Zero volume or zero decay still render. |
| `test_synth.py` | `test_clamp_keeps_every_number_in_its_range_and_the_waveform_known` |  |  | Clamp keeps every number in its range and the waveform known. |
| `test_synth.py` | `test_values_round_trip_through_strings_as_the_settings_keep_them` |  |  | Values round trip through strings as the settings keep them. |
| `test_synth.py` | `test_write_wav_is_16_bit_mono_at_44100` |  |  | Write wav is 16 bit mono at 44100. |

## dev/studio

65 tests in 6 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_audio.py` | `test_another_rate_becomes_the_mixes_rate_with_the_same_sound` |  |  | Another rate becomes the mixes rate with the same sound. |
| `test_audio.py` | `test_going_down_drops_what_the_new_rate_cannot_hold` |  |  | Going down drops what the new rate cannot hold. |
| `test_audio.py` | `test_the_same_rate_and_an_empty_sound_stay_as_they_are` |  |  | The same rate and an empty sound stay as they are. |
| `test_audio.py` | `test_one_channel_goes_to_both_sides_and_more_than_two_lose_the_rest` |  |  | One channel goes to both sides and more than two lose the rest. |
| `test_audio.py` | `test_a_voice_file_loads_as_stereo_at_the_mixes_rate` |  |  | A voice file loads as stereo at the mixes rate. |
| `test_audio.py` | `test_what_is_no_sound_file_says_so` |  |  | What is no sound file says so. |
| `test_audio.py` | `test_every_format_is_written_and_read_back` |  |  | Every format is written and read back. |
| `test_audio.py` | `test_an_unknown_format_and_a_failed_write_leave_nothing` |  |  | An unknown format and a failed write leave nothing. |
| `test_audio.py` | `test_the_output_gets_16_bit_samples_that_never_wrap` |  |  | The output gets 16 bit samples that never wrap. |
| `test_audio.py` | `test_a_drawing_gets_the_lowest_and_highest_sample_of_each_part` |  |  | A drawing gets the lowest and highest sample of each part. |
| `test_audio.py` | `test_the_silence_at_the_start_and_the_end_is_cut_and_what_lies_between_stays` |  |  | The silence at the start and the end is cut and what lies between stays. |
| `test_audio.py` | `test_the_level_says_what_counts_as_silence` |  |  | The level says what counts as silence. |
| `test_audio.py` | `test_a_voice_that_is_all_silence_says_so` |  |  | A voice that is all silence says so. |
| `test_main_window.py` | `test_the_icons_are_nexus_at_512_and_128_px` |  |  | The icons are nexus at 512 and 128 px. |
| `test_main_window.py` | `test_the_window_opens_on_the_warm_pad_without_a_voice` |  |  | The window opens on the warm pad without a voice. |
| `test_main_window.py` | `test_without_an_output_the_status_line_says_so` |  |  | Without an output the status line says so. |
| `test_main_window.py` | `test_a_preset_fills_the_controls_and_a_moved_control_says_custom` |  |  | A preset fills the controls and a moved control says custom. |
| `test_main_window.py` | `test_the_sliders_show_their_value_with_its_unit` |  |  | The sliders show their value with its unit. |
| `test_main_window.py` | `test_a_sound_file_becomes_the_voice` |  |  | A sound file becomes the voice. |
| `test_main_window.py` | `test_remove_silence_cuts_the_voice_in_the_window_and_leaves_the_file` |  |  | Remove silence cuts the voice in the window and leaves the file. |
| `test_main_window.py` | `test_a_voice_softer_than_the_level_stays_and_the_level_is_remembered` |  |  | A voice softer than the level stays and the level is remembered. |
| `test_main_window.py` | `test_save_a_copy_writes_the_voice_alone_as_it_is_now` |  |  | Save a copy writes the voice alone as it is now. |
| `test_main_window.py` | `test_a_spoken_text_is_offered_as_voice_copy` |  |  | A spoken text is offered as voice copy. |
| `test_main_window.py` | `test_the_top_row_is_four_pills_of_one_width` |  |  | The top row is four pills of one width. |
| `test_main_window.py` | `test_without_a_voice_length_sets_how_long_the_mix_lasts` |  |  | Without a voice length sets how long the mix lasts. |
| `test_main_window.py` | `test_with_a_voice_length_is_lead_in_voice_and_tail_and_moving_it_sets_the_tail` |  |  | With a voice length is lead in voice and tail and moving it sets the tail. |
| `test_main_window.py` | `test_reset_puts_the_background_and_the_mix_on_their_defaults_and_keeps_the_voice` |  |  | Reset puts the background and the mix on their defaults and keeps the voice. |
| `test_main_window.py` | `test_the_open_dialog_remembers_its_folder_and_cancel_changes_nothing` |  |  | The open dialog remembers its folder and cancel changes nothing. |
| `test_main_window.py` | `test_what_is_no_sound_file_is_said_and_the_voice_stays` |  |  | What is no sound file is said and the voice stays. |
| `test_main_window.py` | `test_a_spoken_text_becomes_the_voice_and_cancel_changes_nothing` |  |  | A spoken text becomes the voice and cancel changes nothing. |
| `test_main_window.py` | `test_play_makes_the_mix_draws_it_and_plays_it` |  |  | Play makes the mix draws it and plays it. |
| `test_main_window.py` | `test_a_mix_is_made_again_only_after_a_change` |  |  | A mix is made again only after a change. |
| `test_main_window.py` | `test_a_mix_too_loud_says_it_was_turned_down` |  |  | A mix too loud says it was turned down. |
| `test_main_window.py` | `test_try_background_plays_it_alone_and_leaves_the_mix` |  |  | Try background plays it alone and leaves the mix. |
| `test_main_window.py` | `test_save_writes_the_mix_that_was_heard_without_making_it_again` |  |  | Save writes the mix that was heard without making it again. |
| `test_main_window.py` | `test_save_makes_the_mix_first_when_it_was_not_played` |  |  | Save makes the mix first when it was not played. |
| `test_main_window.py` | `test_the_save_dialog_offers_the_last_format_and_adds_the_suffix` |  |  | The save dialog offers the last format and adds the suffix. |
| `test_main_window.py` | `test_an_unknown_format_and_a_failed_write_are_said` |  |  | An unknown format and a failed write are said. |
| `test_main_window.py` | `test_the_remix_is_remembered` |  |  | The remix is remembered. |
| `test_main_window.py` | `test_a_voice_file_that_is_gone_is_left_out` |  |  | A voice file that is gone is left out. |
| `test_main_window.py` | `test_in_a_thread_the_buttons_wait_and_the_mix_arrives` |  |  | In a thread the buttons wait and the mix arrives. |
| `test_mix.py` | `test_without_a_voice_the_background_lasts_the_length_set` |  |  | Without a voice the background lasts the length set. |
| `test_mix.py` | `test_with_a_voice_it_is_the_lead_in_the_voice_and_the_tail` |  |  | With a voice it is the lead in the voice and the tail. |
| `test_mix.py` | `test_the_volumes_scale_each_track` |  |  | The volumes scale each track. |
| `test_mix.py` | `test_the_background_fades_in_and_out` |  |  | The background fades in and out. |
| `test_mix.py` | `test_a_mix_too_loud_is_turned_down_as_a_whole` |  |  | A mix too loud is turned down as a whole. |
| `test_mix.py` | `test_values_of_another_version_become_valid` |  |  | Values of another version become valid. |
| `test_pad.py` | `test_every_preset_has_its_sound_and_starts_from_valid_numbers` |  |  | Every preset has its sound and starts from valid numbers. |
| `test_pad.py` | `test_the_chords_notes_are_in_tune` |  |  | The chords notes are in tune. |
| `test_pad.py` | `test_a_cycle_holds_only_harmonics_below_16_khz_and_peaks_at_one` |  |  | A cycle holds only harmonics below 16 khz and peaks at one. |
| `test_pad.py` | `test_a_background_is_stereo_as_long_as_asked_and_as_loud_as_level` |  |  | A background is stereo as long as asked and as loud as level. |
| `test_pad.py` | `test_the_same_numbers_give_the_same_sound` |  |  | The same numbers give the same sound. |
| `test_pad.py` | `test_the_note_that_sounds_is_the_key` |  |  | The note that sounds is the key. |
| `test_pad.py` | `test_tone_makes_it_brighter` |  |  | Tone makes it brighter. |
| `test_pad.py` | `test_movement_makes_the_tone_drift_over_time` |  |  | Movement makes the tone drift over time. |
| `test_pad.py` | `test_space_lets_the_sound_ring_on` |  |  | Space lets the sound ring on. |
| `test_pad.py` | `test_convolving_in_blocks_is_convolving` |  |  | Convolving in blocks is convolving. |
| `test_pad.py` | `test_values_of_another_version_become_valid` |  |  | Values of another version become valid. |
| `test_player.py` | `test_without_an_output_nothing_plays_and_the_end_is_said_at_once` |  |  | Without an output nothing plays and the end is said at once. |
| `test_player.py` | `test_play_without_an_output_says_so` |  |  | Play without an output says so. |
| `test_speak_dialog.py` | `test_text_to_speech_is_found_in_the_checkout_and_missed_elsewhere` |  |  | Text to speech is found in the checkout and missed elsewhere. |
| `test_speak_dialog.py` | `test_a_text_is_spoken_saved_and_the_dialog_accepts` |  |  | A text is spoken saved and the dialog accepts. |
| `test_speak_dialog.py` | `test_a_failure_is_shown_and_make_works_again` |  |  | A failure is shown and make works again. |
| `test_speak_dialog.py` | `test_without_the_engine_the_dialog_says_where_to_set_it_up` |  |  | Without the engine the dialog says where to set it up. |
| `test_speak_dialog.py` | `test_without_text_to_speech_the_dialog_says_so` |  |  | Without text to speech the dialog says so. |

## dev/text

45 tests in 5 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_engine.py` | `test_a_text_is_cut_after_each_sentence` |  |  | A text is cut after each sentence. |
| `test_engine.py` | `test_an_abbreviation_an_initial_and_a_lower_case_word_end_no_sentence` |  |  | An abbreviation an initial and a lower case word end no sentence. |
| `test_engine.py` | `test_an_empty_line_is_a_paragraph_and_a_line_break_a_space` |  |  | An empty line is a paragraph and a line break a space. |
| `test_engine.py` | `test_only_the_english_female_voices_are_offered_american_first` |  |  | Only the english female voices are offered american first. |
| `test_engine.py` | `test_a_text_with_letters_of_another_script_is_not_english` |  |  | A text with letters of another script is not english. |
| `test_engine.py` | `test_the_pinned_files_are_the_half_precision_model_and_the_voices` |  |  | The pinned files are the half precision model and the voices. |
| `test_engine.py` | `test_fetch_downloads_what_is_missing_and_checks_it` |  |  | Fetch downloads what is missing and checks it. |
| `test_engine.py` | `test_fetch_keeps_no_file_that_is_not_the_pinned_one` |  |  | Fetch keeps no file that is not the pinned one. |
| `test_engine.py` | `test_a_text_is_spoken_a_sentence_at_a_time` |  |  | A text is spoken a sentence at a time. |
| `test_engine.py` | `test_the_voice_and_the_speed_have_defaults_and_limits` |  |  | The voice and the speed have defaults and limits. |
| `test_engine.py` | `test_a_cancel_ends_a_speech_at_the_next_sentence` |  |  | A cancel ends a speech at the next sentence. |
| `test_engine.py` | `test_a_new_speak_takes_the_place_of_the_one_being_made` |  |  | A new speak takes the place of the one being made. |
| `test_engine.py` | `test_what_cannot_be_spoken_is_said_and_the_loop_goes_on` |  |  | What cannot be spoken is said and the loop goes on. |
| `test_engine.py` | `test_only_english_is_spoken` |  |  | A voice of another language and a male voice, though the model has them, and a text in another script are all refused. |
| `test_engine.py` | `test_the_last_speech_is_saved_in_each_format` |  |  | The last speech is saved in each format. |
| `test_engine.py` | `test_a_long_speech_is_written_a_second_at_a_time` |  |  | A long speech is written a second at a time. |
| `test_engine.py` | `test_a_save_that_cannot_be_done_is_said` |  |  | A save that cannot be done is said. |
| `test_engine.py` | `test_the_reader_takes_commands_and_ends_with_a_quit` |  |  | The reader takes commands and ends with a quit. |
| `test_engine.py` | `test_a_save_while_a_text_is_spoken_is_refused_and_the_speech_goes_on` |  |  | A save while a text is spoken is refused and the speech goes on. |
| `test_engine_setup.py` | `test_the_engine_lives_in_the_suites_folder_outside_the_checkout` |  |  | The engine lives in the suites folder outside the checkout. |
| `test_engine_setup.py` | `test_installed_needs_the_python_the_packages_and_the_model_files` |  |  | Installed needs the python the packages and the model files. |
| `test_engine_setup.py` | `test_uv_makes_the_venv_with_a_python_of_its_own` |  |  | Uv makes the venv with a python of its own. |
| `test_engine_setup.py` | `test_without_uv_the_newest_fitting_python_makes_it` |  |  | Without uv the newest fitting python makes it. |
| `test_engine_setup.py` | `test_with_neither_the_message_says_what_to_install` |  |  | With neither the message says what to install. |
| `test_main_window.py` | `test_the_info_text_links_to_the_apps_place_in_the_wiki` |  |  | The info text links to the apps place in the wiki. |
| `test_main_window.py` | `test_the_icons_are_nexus_at_512_and_128_px` |  |  | The icons are nexus at 512 and 128 px. |
| `test_main_window.py` | `test_the_window_opens_on_the_engine_and_lists_its_voices` |  |  | The window opens on the engine and lists its voices. |
| `test_main_window.py` | `test_without_an_audio_output_the_window_says_so` |  |  | Without an audio output the window says so. |
| `test_main_window.py` | `test_speak_plays_the_parts_as_they_arrive` |  |  | Speak plays the parts as they arrive. |
| `test_main_window.py` | `test_nothing_is_spoken_without_a_text` |  |  | Nothing is spoken without a text. |
| `test_main_window.py` | `test_a_text_in_another_script_is_not_spoken_or_saved` |  |  | A text in another script is not spoken or saved. |
| `test_main_window.py` | `test_stop_cancels_the_speech_and_the_sound` |  |  | Stop cancels the speech and the sound. |
| `test_main_window.py` | `test_a_spoken_text_is_saved_without_making_it_again` |  |  | A spoken text is saved without making it again. |
| `test_main_window.py` | `test_an_unspoken_or_changed_text_is_made_first_without_playing` |  |  | An unspoken or changed text is made first without playing. |
| `test_main_window.py` | `test_save_as_asks_for_the_file_and_adds_the_suffix_of_the_chosen_format` |  |  | Save as asks for the file and adds the suffix of the chosen format. |
| `test_main_window.py` | `test_a_failure_is_shown_and_the_next_speak_clears_it` |  |  | A failure is shown and the next speak clears it. |
| `test_main_window.py` | `test_speak_starts_an_engine_that_stopped_and_then_speaks` |  |  | Speak starts an engine that stopped and then speaks. |
| `test_main_window.py` | `test_the_text_and_the_choices_are_remembered` |  |  | The text and the choices are remembered. |
| `test_main_window.py` | `test_without_the_engine_the_window_sets_it_up` |  |  | Without the engine the window sets it up. |
| `test_main_window.py` | `test_a_setup_step_that_fails_ends_the_setup_and_can_be_tried_again` |  |  | A setup step that fails ends the setup and can be tried again. |
| `test_main_window.py` | `test_no_path_shows_the_user_name` |  |  | Rule 52: the setup hint, the setup's output and a failure show the user's folders as %USERPROFILE%. |
| `test_player.py` | `test_without_an_output_nothing_plays_and_the_end_is_said_at_once` |  |  | Without an output nothing plays and the end is said at once. |
| `test_speech.py` | `test_the_engine_starts_speaks_saves_and_quits` |  |  | The engine starts speaks saves and quits. |
| `test_speech.py` | `test_an_engine_that_ends_by_itself_is_said` |  |  | An engine that ends by itself is said. |
| `test_speech.py` | `test_an_engine_that_cannot_start_is_said` |  |  | An engine that cannot start is said. |

## dev/textcheck

21 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_main_window.py` | `test_the_header_is_nexus_with_the_pills` |  |  | The header is nexus with the pills. |
| `test_main_window.py` | `test_the_pills_follow_the_server` |  |  | The pills follow the server. |
| `test_main_window.py` | `test_without_podman_nothing_runs` |  |  | Without podman nothing runs. |
| `test_main_window.py` | `test_before_the_download_the_window_says_its_size` |  |  | Before the download the window says its size. |
| `test_main_window.py` | `test_check_all_fills_the_files_worst_first_and_a_file_shows_its_problems` |  |  | Check all fills the files worst first and a file shows its problems. |
| `test_main_window.py` | `test_nothing_to_fix` |  |  | Nothing to fix. |
| `test_main_window.py` | `test_only_a_path_in_the_checkout` |  |  | Only a path in the checkout. |
| `test_main_window.py` | `test_a_failing_tool_says_why` |  |  | A failing tool says why. |
| `test_main_window.py` | `test_a_broken_json_file_is_a_failure` |  |  | A broken json file is a failure. |
| `test_main_window.py` | `test_closing_during_a_check_stops_the_languagetool_it_started` |  |  | Closing during a check stops the languagetool it started. |
| `test_main_window.py` | `test_start_and_stop_run_the_tools_server_and_look_again` |  |  | Start and stop run the tools server and look again. |
| `test_main_window.py` | `test_a_server_that_does_not_start` |  |  | A server that does not start. |
| `test_main_window.py` | `test_closing_during_a_check_ends_the_tool` |  |  | Closing during a check ends the tool. |
| `test_results.py` | `test_the_files_come_in_the_tools_order_with_their_counts` |  |  | The files come in the tools order with their counts. |
| `test_results.py` | `test_a_file_the_table_left_out_comes_last_by_its_count` |  |  | A file the table left out comes last by its count. |
| `test_results.py` | `test_the_first_line_and_the_summary` |  |  | The first line and the summary. |
| `test_results.py` | `test_the_end_of_the_output_says_why_it_stopped` |  |  | The end of the output says why it stopped. |
| `test_results.py` | `test_a_problem_has_the_fields_of_the_tools_json` |  |  | The tool's Problem and this one stay alike: the --json file fills every field. |
| `test_results.py` | `test_without_podman_nothing_else_is_asked` |  |  | Without podman nothing else is asked. |
| `test_results.py` | `test_the_server_as_the_tool_sees_it` |  |  | The tool's own podman call and shared_server(), with podman replaced: no test runs podman. |
| `test_results.py` | `test_the_tool_takes_the_podman_in_wsl_when_this_machine_has_none` |  |  | Rule 65: on Windows podman lives in WSL. |

## dev/website

51 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_article.py` | `test_copy_has_a_line_for_every_app_and_category` |  |  | A new app in the portal fails here until copy.md has its line (owner, 25-11-2026: kept in sync). |
| `test_article.py` | `test_missing_names_an_app_without_a_line_and_a_line_for_nothing` |  |  | Missing names an app without a line and a line for nothing. |
| `test_article.py` | `test_every_part_of_the_copy_is_there` |  |  | Every part of the copy is there. |
| `test_article.py` | `test_the_page_shows_every_portal_app_and_no_development_app` |  |  | The page shows every portal app and no development app. |
| `test_article.py` | `test_the_article_gives_no_count_of_apps` |  |  | A count goes out of date (owner, 25-12-2026): the ecosystem's lines stand where the counts stood. |
| `test_article.py` | `test_the_page_links_the_release_the_wiki_the_video_and_github` |  |  | The page links the release the wiki the video and github. |
| `test_article.py` | `test_the_license_and_the_disclaimer_are_the_readmes` |  |  | The license and the disclaimer are the readmes. |
| `test_article.py` | `test_a_readme_link_points_at_the_repository` |  |  | A readme link points at the repository. |
| `test_article.py` | `test_the_changes_board_mark_follows_apps_toml` |  |  | The changes board mark follows apps toml. |
| `test_article.py` | `test_the_driver_card_comes_first_with_the_nagi_logo` |  |  | Two cards high, with the logo and its license (owner, 19-12-2026). |
| `test_article.py` | `test_stills_and_hero_go_along_when_there_are_some` |  |  | Stills and hero go along when there are some. |
| `test_article.py` | `test_write_puts_every_file_beside_the_page` |  |  | Write puts every file beside the page. |
| `test_article.py` | `test_every_file_of_the_page_exists` |  |  | Every file of the page exists. |
| `test_article.py` | `test_every_link_between_the_pages_leads_to_a_file` |  |  | The preview and the website: a tab of the menu bar, a picture and a style sheet are all there (owner, 29-12-2026). |
| `test_article.py` | `test_a_new_style_file_gets_a_new_link` |  |  | No browser shows a new page with the style file it kept of the old one (owner, 29-12-2026). |
| `test_article.py` | `test_the_quickfix_card_has_only_its_line_from_the_copy` |  |  | The quickfix card is like every other card: its one line from copy.md, no list of names under it (owner, 26-11-2026). |
| `test_article.py` | `test_and_more_sits_above_the_safety_band` |  |  | And more sits above the safety band. |
| `test_article.py` | `test_changes_and_publish_touch_only_the_articles_files` |  |  | Changes and publish touch only the articles files. |
| `test_article.py` | `test_publish_commands_commit_every_change_in_the_folder_and_push` |  |  | Run against a local bare repository: the commit has the article's files and the folder's other changes, its message, and reaches the remote (owner, 15-12-2026: the CHANGELOG needed a commit by hand). |
| `test_article.py` | `test_unsent_lists_what_github_lacks_until_the_push` |  |  | An Export into the website's folder writes the article without a commit (owner, 30-11-2026: the app said Up to date). |
| `test_article.py` | `test_unsent_is_empty_without_git` |  |  | Unsent is empty without git. |
| `test_article.py` | `test_each_headline_line_in_the_copy_is_a_line_on_the_page` |  |  | copy.md sets where the headline breaks: a line there is a line on the page (owner, 25-11-2026). |
| `test_article.py` | `test_the_specs_row_has_its_numbers_and_their_notes` |  |  | The board's numbers sit under the hero, a label with asterisks has its note at the bottom (owner, 26-11-2026), and a copy.md without the "Specs" part has no row. |
| `test_article.py` | `test_the_newest_report_is_the_third_page_with_the_menu_bar` |  |  | The benchmark reports in results/: the newest is the site's third page, with the menu bar on top, and the article links it (owner, 22-12-2026). |
| `test_article.py` | `test_every_page_has_the_same_menu_bar` |  |  | Every page has the same menu bar. |
| `test_article.py` | `test_the_trend_shows_each_game_against_the_start_and_the_average_when_all_are_measured` |  |  | Every version is a percentage of the start, and the average of all games is only for a version measured in every game (owner, 22-12-2026). |
| `test_article.py` | `test_a_new_benchmark_is_one_more_version_and_comes_on_top` |  |  | The page is a template (owner, 25-12-2026): a version added at the end of trend.json is the newest on the page, with the others under it, newest first. |
| `test_article.py` | `test_the_trend_keeps_the_start_and_the_ten_newest` |  |  | The trend keeps the start and the ten newest. |
| `test_article.py` | `test_the_runs_under_the_title_come_from_the_games_own_files` |  |  | The runs under the title come from the games own files. |
| `test_article.py` | `test_the_scores_page_waits_until_every_number_was_measured` |  |  | A first score is never published: the page and its link need five runs, every start and the shader's time (owner, 28-12-2026). |
| `test_article.py` | `test_the_scores_compare_the_board_with_each_card` |  |  | The scores compare the board with each card. |
| `test_article.py` | `test_a_scene_shows_its_newest_result_against_the_start` |  |  | A scene shows its newest result against the start. |
| `test_article.py` | `test_geekbench_waits_for_all_runs_of_every_test` |  |  | The page itself does not wait for it. |
| `test_article.py` | `test_a_score_is_the_average_of_all_runs_with_the_lowest_and_the_highest` |  |  | No single run is the truth, not the middle one either (owner, 29-12-2026). |
| `test_article.py` | `test_geekbench_shows_the_strong_and_the_weak_side_first_and_then_the_change` |  |  | Geekbench shows the strong and the weak side first and then the change. |
| `test_article.py` | `test_the_peaks_go_up_in_green_and_down_in_orange` |  |  | The owner's design of 29-12-2026, for every page with results that go up or down. |
| `test_article.py` | `test_home_has_the_websites_own_license_and_disclaimer` |  |  | Asked for by the owner, 29-12-2026. |
| `test_article.py` | `test_the_legal_texts_use_the_same_terms_on_every_page` |  |  | The owner's list of 29-12-2026: licensed under, affiliated with, endorsed by, trademarks, respective owners and non-commercial project. |
| `test_article.py` | `test_the_trend_and_the_report_end_with_the_disclaimers_line` |  |  | The line links Home's license and disclaimer (owner, 25-12-2026). |
| `test_article.py` | `test_without_versions_the_trend_says_the_start_is_still_to_be_measured` |  |  | Without versions the trend says the start is still to be measured. |
| `test_main_window.py` | `test_a_row_for_every_app` |  |  | A row for every app. |
| `test_main_window.py` | `test_current_stills_cannot_be_taken_again` |  |  | Current stills cannot be taken again. |
| `test_main_window.py` | `test_export_never_takes_a_folder_that_is_there` |  |  | Export never takes a folder that is there. |
| `test_main_window.py` | `test_export_writes_into_a_git_checkout_itself` |  |  | A git checkout, as the website's (owner, 26-11-2026): the article goes straight in, no dated folder. |
| `test_main_window.py` | `test_publish_says_when_the_website_is_behind` |  |  | Publish says when the website is behind. |
| `test_main_window.py` | `test_website_url_from_the_remote_or_the_cname` |  |  | Website url from the remote or the cname. |
| `test_main_window.py` | `test_the_globe_is_on_with_a_website` |  |  | The globe is on with a website. |
| `test_main_window.py` | `test_only_this_suites_website_and_its_own_settings` |  |  | The twin publishes only to its own suite's website, and keeps its folders under its own name in the settings file both twins share (owner, 26-11-2026: the PS5 article was pushed to the BC-250 website). |
| `test_main_window.py` | `test_the_preview_is_the_whole_website` |  |  | Every tab of the menu bar opens in it (owner, 29-12-2026), and nothing of an older preview stays. |
| `test_main_window.py` | `test_the_pencil_opens_copy_md` |  |  | The pencil beside the line that names copy.md opens the file in the default editor (owner, 26-11-2026). |
| `test_main_window.py` | `test_check_says_why_the_website_is_behind` |  |  | python -m nexus_website --check, for Nexus Release Tool's banner: a line per reason and exit 1, or exit 0. |

## portal

295 tests in 23 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_autostart.py` | `test_on_and_off` |  |  | On and off. |
| `test_autostart.py` | `test_the_program_it_starts` |  |  | The installed portal's own program; from a checkout, core's checkout_start(). |
| `test_autostart.py` | `test_windows_writes_the_shortcut` |  |  | Windows writes the shortcut. |
| `test_autostart.py` | `test_the_pill_writes_and_removes_the_shortcut` |  |  | The pill writes and removes the shortcut. |
| `test_autostart.py` | `test_the_pill_goes_back_when_windows_refuses` |  |  | The pill goes back when windows refuses. |
| `test_batteries.py` | `test_read_gives_each_device_with_a_battery_in_windows_order` |  |  | Read gives each device with a battery in windows order. |
| `test_batteries.py` | `test_read_without_a_device_gives_nothing` |  |  | Read without a device gives nothing. |
| `test_batteries.py` | `test_device_reads_the_kind_from_windows_category` |  |  | Device reads the kind from windows category. |
| `test_batteries.py` | `test_tooltip_names_the_kind_the_model_and_the_level` |  |  | Tooltip names the kind the model and the level. |
| `test_batteries.py` | `test_the_header_shows_a_battery_per_device_left_of_the_settings_symbol` |  |  | The header shows a battery per device left of the settings symbol. |
| `test_bigpicture.py` | `test_the_sound_is_there_and_the_right_length` |  |  | The sound is there and the right length. |
| `test_bigpicture.py` | `test_the_welcome_is_there_and_has_a_volume_of_its_own` |  |  | The welcome is there and has a volume of its own. |
| `test_bigpicture.py` | `test_a_sound_is_read_ahead_only_when_it_can_play` |  |  | A sound is read ahead only when it can play. |
| `test_bigpicture.py` | `test_sounds_stay_silent_without_output_or_when_off` |  |  | Sounds stay silent without output or when off. |
| `test_bigpicture.py` | `test_stick_needs_a_real_push_and_goes_along_its_stronger_axis` |  |  | Stick needs a real push and goes along its stronger axis. |
| `test_bigpicture.py` | `test_steams_virtual_pad_only_when_steam_started_the_portal` |  |  | Steams virtual pad only when steam started the portal. |
| `test_bigpicture.py` | `test_buttons_become_actions_and_a_held_direction_repeats` |  |  | Buttons become actions and a held direction repeats. |
| `test_bigpicture.py` | `test_the_stick_moves_once_per_push_and_a_new_direction_acts_at_once` |  |  | The stick moves once per push and a new direction acts at once. |
| `test_bigpicture.py` | `test_no_pygame_means_no_controller_and_no_error` |  |  | No pygame means no controller and no error. |
| `test_bigpicture.py` | `test_nearest_tile_in_a_direction` |  |  | Nearest tile in a direction. |
| `test_bigpicture.py` | `test_left_and_right_stay_in_the_row_past_a_pill_that_is_grayed_out` |  |  | Right on Wallpaper went up to Sound while Particles beside it was grayed out (owner, 16-12-2026). |
| `test_bigpicture.py` | `test_view_has_a_tile_per_app_and_shows_each_state` |  |  | View has a tile per app and shows each state. |
| `test_bigpicture.py` | `test_every_mark_is_drawn_in_the_icons_lower_corners` |  |  | The triangle at the left, the dot, the circle or a symbol at the right, all in the orange. |
| `test_bigpicture.py` | `test_the_view_is_the_window_with_the_suites_name` |  |  | One view (owner, 01-11-2026): the window's central widget, the header without an icon (owner, 04-12-2026), the suite's name as the title. |
| `test_bigpicture.py` | `test_powered_by_nagi_stands_at_the_right_of_the_status` |  |  | Owner, 22-12-2026: on the line of the date and time, at the right edge, the text as large as the status and bold, the logo larger; a narrow window gives the line to the status. |
| `test_bigpicture.py` | `test_the_nagi_logo_stands_on_a_dark_ground_in_the_light_theme_only` |  |  | Owner, 22-12-2026: its yellow letters are hard to read on Silver. |
| `test_bigpicture.py` | `test_the_play_symbol_plays_the_portal_tour_and_the_book_opens_the_wiki` |  |  | Owner, 14-11-2026: the play symbol beside the book (owner, 04-12-2026: in place of the icon) plays the Portal Tour in the portal (the wiki's video), the book opens the wiki (owner, 29-11-2026: the name itself no longer does); a tour that cannot be played opens the wiki's Portal Tour page in the browser. |
| `test_bigpicture.py` | `test_the_portal_opens_with_the_intro_and_its_sound` |  |  | The intro plays before the portal shows itself (owner, 01-11-2026): dark from its first frame, the suite's name in capitals; its sound plays; when it ends the focus is on the first tile and the controller listens. |
| `test_bigpicture.py` | `test_a_skipped_intro_gets_no_welcome_and_sound_off_none_either` |  |  | The welcome follows only an intro that played to its end (owner, 20-11-2026): a skip stops the intro's sound and goes straight to the portal. |
| `test_bigpicture.py` | `test_the_intro_draws_the_suites_name_in_capitals_and_the_1024_px_icon` |  |  | The intro draws the suites name in capitals and the 1024 px icon. |
| `test_bigpicture.py` | `test_any_key_skips_the_intro_and_stops_its_sound` |  |  | Any key skips the intro and stops its sound. |
| `test_bigpicture.py` | `test_the_controller_skips_the_intro` |  |  | The controller skips the intro. |
| `test_bigpicture.py` | `test_no_mode_is_kept_and_nothing_switches` |  |  | No Suite Desktop Mode (owner, 01-11-2026): no mode pill, no F11, no setting. |
| `test_bigpicture.py` | `test_b_right_after_the_focus_came_back_is_the_press_that_closed_an_app` |  |  | B closes an app (owner, 12-11-2026), and the portal behind it gets the focus at once and reads the same controller: that press must not close the portal too. |
| `test_bigpicture.py` | `test_escape_and_b_close_the_portal_but_skip_the_intro_first` |  |  | Escape closes the portal (owner, 01-11-2026: "ESC does not close the board"), B too with nothing open, without a question (owner, 12-11-2026); while the intro plays, either skips it instead. |
| `test_bigpicture.py` | `test_sound_off_is_kept_and_silences_the_intro` |  |  | Sound off is kept and silences the intro. |
| `test_bigpicture.py` | `test_without_an_audio_output_the_pill_is_disabled_with_a_reason` |  |  | Without an audio output the pill is disabled with a reason. |
| `test_bigpicture.py` | `test_the_header_has_big_symbols_under_the_title_and_the_status` |  |  | Big symbols in place of the pills (owner, 05-11-2026): all the same square size, their row under the title from the left edge (owner, 02-12-2026; no icon, owner, 04-12-2026), the wiki, the Portal Tour and the website first and the changelog last, the status' line between the title and the row; ☰ at the top right, level with the title, then minimize (owner, 25-11-2026) and the close symbol in the corner (owner, 12-11-2026). |
| `test_bigpicture.py` | `test_a_symbols_badge_and_its_disabled_look` |  |  | The badge holds a short figure; a disabled symbol draws its glyph muted, an enabled one in its own color. |
| `test_bigpicture.py` | `test_the_symbols_and_the_pills_work_as_before` |  |  | The symbols and the pills work as before. |
| `test_bigpicture.py` | `test_the_focus_reaches_the_symbols_and_back_with_the_controller` |  |  | The focus reaches the symbols and back with the controller. |
| `test_bigpicture.py` | `test_the_settings_page_holds_the_settings` |  |  | The Settings page behind ☰ (owner, 04-11-2026, as the Windows Portable Suite's portal): the ☰ pill or the controller's ☰ button shows it in place of the category strip and the tiles, under the same header; its pills (Desktop icons, Sound, the music and its track, the theme, the wallpaper, the clock, the weather and the touchpad, owner 05-11-2026 and 14-11-2026; Particles and Start at login, owner 14-12-2026; Particles II, owner 16-12-2026), in rows of five, work as before; B, Escape or ☰ again go back to the tiles. |
| `test_bigpicture.py` | `test_the_arrow_keys_move_from_a_symbol_and_enter_presses_a_button` |  |  | The arrow keys move from a symbol and enter presses a button. |
| `test_bigpicture.py` | `test_the_local_build_banner_is_in_the_view` |  |  | The local build banner is in the view. |
| `test_bigpicture.py` | `test_arrow_keys_move_between_tiles_and_enter_opens` |  |  | Arrow keys move between tiles and enter opens. |
| `test_bigpicture.py` | `test_the_controller_moves_opens_and_switches_category` |  |  | The controller moves opens and switches category. |
| `test_bigpicture.py` | `test_the_controller_is_ignored_while_the_portal_has_no_focus` |  |  | The controller is ignored while the portal has no focus. |
| `test_bigpicture.py` | `test_a_tile_that_is_not_installed_offers_to_install_it` |  |  | A tile that is not installed offers to install it. |
| `test_bigpicture.py` | `test_an_app_with_several_ways_to_open_offers_a_menu` |  |  | An app with several ways to open offers a menu. |
| `test_bigpicture.py` | `test_the_tile_menu_holds_every_action` |  |  | X, the Menu key or a right click (owner, 01-11-2026: the desktop's buttons are gone; 02-12-2026: a right click opens it, also on a tile with an update): Open, Install (Update, Reinstall), Uninstall and Shortcut to Desktop, grayed out where they cannot act now; check has no Uninstall. |
| `test_bigpicture.py` | `test_y_updates_the_app_and_a_right_click_does_not` |  |  | Y on a tile (owner, 04-11-2026, as the Windows Portable Suite's portal): its update, through install() and so with the board warning for an app that changes the board; no menu. |
| `test_bigpicture.py` | `test_the_controller_drives_a_menu_with_keys` |  |  | The controller drives a menu with keys. |
| `test_bigpicture.py` | `test_an_install_stays_in_the_view` |  |  | An install stays in the view. |
| `test_bigpicture.py` | `test_the_legend_names_the_keys` |  |  | The legend names the keys. |
| `test_bigpicture.py` | `test_wallpaper_and_veil_reach_the_view` |  |  | Wallpaper and veil reach the view. |
| `test_bigpicture.py` | `test_the_waves_only_without_a_wallpaper` |  |  | A theme with waves draws them behind the portal's main view, only without a wallpaper (owner, 14-12-2026). |
| `test_bigpicture.py` | `test_the_particles_pill` |  |  | The Particles pill (owner, 14-12-2026): off at first and remembered; on, the particles fall behind the main view. |
| `test_bigpicture.py` | `test_the_particles_ii_pill` |  |  | The Particles II pill (owner, 16-12-2026): off at first and remembered, in Gunmetal alone and without a wallpaper, as Particles; turning one of the two on turns the other off. |
| `test_bigpicture.py` | `test_the_motion_sensor_is_on_only_while_asked` |  |  | turning() passes the controller's turn on; MOTION_REST s after the last question the sensor goes off, as when a game takes the focus. |
| `test_bigpicture.py` | `test_the_source_asks_sdl_for_the_pads_turn` |  |  | The motion sensor goes on at the first question, for a pad that has one; the pad that turns the most counts; rest() turns it off. |
| `test_bigpicture.py` | `test_the_sdl_pygame_loaded_is_found` |  |  | The motion sensor is asked from pygame-ce's own SDL; a library that is not loaded gives None. |
| `test_bigpicture.py` | `test_the_view_scales_down_for_a_handheld_screen` |  |  | The view scales down for a handheld screen. |
| `test_bigpicture.py` | `test_the_weather_symbol_fits_its_place_at_every_screen_scale` |  |  | The symbol is as large as a line of text at every scale of the screen (owner, 24-11-2026: at 150 % on a 3840 px wide screen it was drawn 1.5 times too large and cut off). |
| `test_bigpicture.py` | `test_each_category_keeps_its_own_columns` |  |  | Each category keeps its own columns. |
| `test_bigpicture.py` | `test_r3_toggles_the_on_screen_keyboard_in_a_dialog_too` |  |  | R3 (owner, 05-11-2026): Windows' touch keyboard, also while a question or the file dialog is open, where text is typed; when the desktop has none, the window says what to do. |
| `test_bigpicture.py` | `test_every_controller_action_plays_the_short_sound` |  |  | blob.wav on every controller action (owner, 05-11-2026), not on the button that skips the intro, and not with the Sound setting off. |
| `test_bigpicture.py` | `test_keys_and_clicks_play_the_short_sound_too` |  |  | The short sound on every action whatever it comes from (owner, 05-11-2026): a key that acts, a click on a tile or a symbol, the shortcuts, and a controller Steam turns into keys; not on a key that does nothing, a held key's repeats, a click on the room around the tiles or on text that only shows, and once for a click. |
| `test_bigpicture.py` | `test_the_key_that_skips_the_intro_is_silent` |  |  | The key that skips the intro is silent. |
| `test_bigpicture.py` | `test_the_settings_page_scrolls_to_the_pill_with_the_focus` |  |  | On a handheld's screen (1280 x 720) the page scrolls when its rows do not fit, and the focus takes it along, to the last pill too. |
| `test_changelog.py` | `test_entries_join_wrapped_lines_and_keep_paragraphs` |  |  | Entries join wrapped lines and keep paragraphs. |
| `test_changelog.py` | `test_only_added_fixed_and_breaking_are_shown` |  |  | Owner, 29-11-2026: the release lines with the pins stay out. |
| `test_changelog.py` | `test_the_release_stamp_is_the_versions_release_entry` |  |  | The release stamp is the versions release entry. |
| `test_changelog.py` | `test_an_unreadable_changelog_is_empty` |  |  | An unreadable changelog is empty. |
| `test_changelog.py` | `test_the_title_row_has_the_info_the_installed_count_and_the_notice` |  |  | After the title (owner, 22-12-2026: no orange box): the "i" and the installed count, each in a white box, as high as each other, then the updates' notice. |
| `test_changelog.py` | `test_the_info_names_the_version_and_its_release_date` |  |  | The info names the version and its release date. |
| `test_changelog.py` | `test_the_globe_opens_the_website` |  |  | The globe opens the website. |
| `test_changelog.py` | `test_the_changelog_is_always_orange` |  |  | Orange whether opened or not (owner, 02-12-2026), the wiki and the website in the theme's text. |
| `test_changelog.py` | `test_the_changelog_shows_the_portal_then_the_apps_newest_first` |  |  | The changelog shows the portal then the apps newest first. |
| `test_design.py` | `test_a_size_scales_and_keeps_its_least` |  |  | A size scales and keeps its least. |
| `test_design.py` | `test_the_view_takes_its_sizes_from_the_design` |  |  | The view's names are the design's, not copies: a change in design.py changes the view. |
| `test_design.py` | `test_no_font_size_is_written_into_the_view` |  |  | Every font size of the view is a name of the design (owner, 05-12-2026): none is a number in the code. |
| `test_design.py` | `test_no_color_is_written_into_the_view` |  |  | Every color of the view comes from the theme, its own ones from PORTAL_THEMES (owner, 05-12-2026). |
| `test_desktop_icons.py` | `test_add_and_remove_only_the_apps_icons` |  |  | Add and remove only the apps icons. |
| `test_desktop_icons.py` | `test_an_icon_without_a_menu_entry_is_not_the_suites` |  |  | An icon without a menu entry is not the suites. |
| `test_desktop_icons.py` | `test_no_menu_or_desktop_folder` |  |  | No menu or desktop folder. |
| `test_desktop_icons.py` | `test_the_menu_is_the_suites_folder_of_the_start_menu` |  |  | The menu is the suites folder of the start menu. |
| `test_desktop_icons.py` | `test_the_desktop_is_the_folder_windows_names` |  |  | Windows says where the Desktop is (it may be moved); elsewhere, and when Windows has no answer, ~/Desktop. |
| `test_desktop_icons.py` | `test_remove_leaves_the_shortcuts_the_user_chose` |  |  | Remove leaves the shortcuts the user chose. |
| `test_desktop_icons.py` | `test_a_shortcut_starts_the_tiles_program` |  |  | Named after the tile, for the program of its launch command with its arguments (owner, 02-12-2026); none while that program is not there. |
| `test_desktop_icons.py` | `test_a_launch_command_is_read_as_windows_writes_it` |  |  | A backslash is part of a path, quotes hold a path with spaces, and %VARIABLES% are filled in for the program only. |
| `test_install.py` | `test_a_release_without_board_test_or_quickfix_is_refused` |  |  | A release without board test or quickfix is refused. |
| `test_keyboard.py` | `test_r3_shows_the_keyboard_and_hides_it_again` |  |  | R3 shows the keyboard and hides it again. |
| `test_keyboard.py` | `test_a_host_that_does_not_run_is_started_and_asked_again` |  |  | A host that does not run is started and asked again. |
| `test_keyboard.py` | `test_a_host_that_never_answers_is_said_once` |  |  | A host that never answers is said once. |
| `test_keyboard.py` | `test_r3_while_the_host_wakes_up_does_nothing` |  |  | R3 while the host wakes up does nothing. |
| `test_keyboard.py` | `test_a_windows_without_a_touch_keyboard_says_so` |  |  | A windows without a touch keyboard says so. |
| `test_log.py` | `test_an_install_an_update_and_an_uninstall` |  |  | An install an update and an uninstall. |
| `test_log.py` | `test_an_install_that_fails_is_an_error` |  |  | An install that fails is an error. |
| `test_log.py` | `test_an_app_that_opens` |  |  | An app that opens. |
| `test_log.py` | `test_the_settings` |  |  | The settings. |
| `test_log.py` | `test_a_setting_windows_refuses_is_no_change` |  |  | A setting windows refuses is no change. |
| `test_log.py` | `test_the_weathers_place_is_not_in_the_log` |  |  | The place can be where the user lives: not when it is chosen, and not when its forecast does not open, with core's own line of the message. |
| `test_log.py` | `test_errors_nobody_saw` |  |  | Errors nobody saw. |
| `test_manifest.py` | `test_required_apps_first_check_before_the_others` |  |  | Required apps first check before the others. |
| `test_manifest.py` | `test_an_app_of_quickfixes_has_a_tile_per_quickfix` |  |  | An app of quickfixes has a tile per quickfix. |
| `test_manifest.py` | `test_rejects_a_bad_quickfix` |  |  | Rejects a bad quickfix. |
| `test_manifest.py` | `test_required_first_then_file_order` |  |  | Required first then file order. |
| `test_manifest.py` | `test_rejects` |  |  | Rejects. |
| `test_manifest.py` | `test_a_withdrawn_release` |  |  | A withdrawn release. |
| `test_manifest.py` | `test_board_change_text` |  |  | What an app changes on the board, for its tooltip and the box at the top of its wiki chapter: one line of plain sentences, however the manifest wraps it; "" in a manifest from before it. |
| `test_manifest.py` | `test_a_category_for_its_tab` |  |  | A category for its tab. |
| `test_manifest.py` | `test_no_app_in_the_development_tab` |  |  | The Development tab holds only Nexus Dashboard's tile: a manifest that puts an app there is refused. |
| `test_manifest.py` | `test_shipped_manifest_has_a_category_for_every_app` |  |  | Shipped manifest has a category for every app. |
| `test_manifest.py` | `test_a_manifest_without_apps_is_a_suite_without_apps_yet` |  |  | A manifest without apps is a suite without apps yet. |
| `test_manifest.py` | `test_short_name_for_the_tile` |  |  | Short name for the tile. |
| `test_manifest.py` | `test_bad_sha_and_toml` |  |  | Bad sha and toml. |
| `test_manifest.py` | `test_shipped_manifest_lists_every_app_with_board_test_first` |  |  | Shipped manifest lists every app with board test first. |
| `test_manifest.py` | `test_shipped_manifest_keeps_what_the_uninstall_reads_on_one_line` |  |  | install.ps1 --uninstall reads name, tag, required, detect and uninstall of each [apps.<key>] line by line (PowerShell has no TOML reader): each must be one line, a string, true or false, or an array of strings. |
| `test_manifest.py` | `test_shipped_manifest_install_scripts_exist` |  |  | Shipped manifest install scripts exist. |
| `test_manifest.py` | `test_board_changing_apps_are_marked` |  |  | Board changing apps are marked. |
| `test_manifest.py` | `test_apps_that_ask_for_an_administrator_are_marked` |  |  | The shield on the tile (owner, 31-12-2026), read from the code, so that no app is forgotten. |
| `test_music.py` | `test_the_portal_ships_its_own_track` |  |  | The portal ships its own track. |
| `test_music.py` | `test_a_track_of_your_own_is_a_copy_in_the_state_folder` |  |  | The user's track is copied into the portal's state folder, in place of the one before; without one the portal plays its own. |
| `test_music.py` | `test_the_player_stays_silent_without_a_track` |  |  | The real player: no track, or one that is gone, makes no player and no error; pause and stop before play too. |
| `test_music.py` | `test_the_music_plays_while_the_portal_is_in_front` |  |  | The music starts once the intro is over, waits while another window has the focus (a game, an app), and plays on when the portal is back. |
| `test_music.py` | `test_the_music_waits_for_the_intro_and_in_the_tray` |  |  | The portal shows itself fullscreen before the intro: the music does not start before the intro has ended. |
| `test_music.py` | `test_the_music_pill_is_apart_from_the_sound_pill` |  |  | Music has a switch of its own (owner, 14-11-2026): off, the music stops and Sound stays as it is, and the other way round; the choice is kept. |
| `test_music.py` | `test_no_music_without_an_audio_output` |  |  | No music without an audio output. |
| `test_music.py` | `test_the_music_waits_for_the_portal_tour` |  |  | The music waits for the portal tour. |
| `test_music.py` | `test_the_music_track_pill` |  |  | The Music track pill: Built-in until the user chooses a track of their own (Custom), which plays at once; The portal's track brings the portal's own back. |
| `test_portal_update.py` | `test_compare_names_the_changed_apps` |  |  | Compare names the changed apps. |
| `test_portal_update.py` | `test_compare_names_a_withdrawn_app` |  |  | Compare names a withdrawn app. |
| `test_portal_update.py` | `test_summary_and_details` |  |  | Summary and details. |
| `test_portal_update.py` | `test_check_reads_the_pins_at_the_release_tag` |  |  | Check reads the pins at the release tag. |
| `test_portal_update.py` | `test_check_without_details_or_release` |  |  | Check without details or release. |
| `test_portal_update.py` | `test_check_reads_the_zips_sha256_and_the_running_build` |  |  | The newest release's SHA256SUMS tells a new build of this version (owner, 03-11-2026); build.sha256 beside the program is what this portal came from. |
| `test_shortcuts.py` | `test_steam_and_the_file_manager` |  |  | Steam and the file manager. |
| `test_shortcuts.py` | `test_youtube_needs_brave_browser` |  |  | Youtube needs brave browser. |
| `test_shortcuts.py` | `test_discord_opens_in_brave` |  |  | Discord (owner, 25-11-2026): its web app in a maximized window of Brave Browser, and a message while it is missing. |
| `test_shortcuts.py` | `test_twitch_opens_in_brave` |  |  | Twitch (owner, 25-11-2026): in a maximized window of Brave Browser, and a message while it is missing. |
| `test_shortcuts.py` | `test_the_weather_opens_its_forecast_in_brave` |  |  | A click on the weather (owner, 02-12-2026): the place's forecast at yr.no, by its coordinates, in a window of Brave Browser. |
| `test_shortcuts.py` | `test_brave_is_found_as_windows_finds_a_program` |  |  | The App Paths entry of brave.exe (only read); nothing off Windows, and no entry for a name nobody has. |
| `test_shortcuts.py` | `test_github_opens_in_the_browser_windows_opens_an_address_with` |  |  | Github opens in the browser windows opens an address with. |
| `test_shortcuts.py` | `test_the_settings_are_pages_of_windows_settings` |  |  | The settings are pages of windows settings. |
| `test_shortcuts.py` | `test_the_screenshot_app_is_snipping_tool` |  |  | Windows' Snipping Tool (owner, 02-12-2026), by its App Paths entry; without it, what is looked for. |
| `test_sources.py` | `test_expected_sha256` |  |  | Expected sha256. |
| `test_sources.py` | `test_release_download_verified_with_sha256sums` |  |  | Release download verified with sha256sums. |
| `test_sources.py` | `test_pinned_sha256_wins_and_mismatch_refuses` |  |  | Pinned sha256 wins and mismatch refuses. |
| `test_sources.py` | `test_a_small_release_takes_the_shared_files_from_an_installed_program` |  |  | Only the small zip is fetched. |
| `test_sources.py` | `test_the_whole_release_when_a_shared_file_is_missing_or_another` |  |  | The whole release when a shared file is missing or another. |
| `test_sources.py` | `test_the_whole_release_without_a_small_one_that_is_right` |  |  | No pin of the small zip, a pin that is not of this release, one that is gone, and a portal without the suite's folder: each time the whole release, checked against its own pin. |
| `test_sources.py` | `test_a_copy_where_the_disk_has_no_links` |  |  | A copy where the disk has no links. |
| `test_sources.py` | `test_a_shared_file_never_lands_outside_the_program` |  |  | A shared file never lands outside the program. |
| `test_sources.py` | `test_a_shared_file_is_read_once_for_all_apps` |  |  | A shared file is read once for all apps. |
| `test_sources.py` | `test_the_portal_update_keeps_its_zip_beside_the_folder` |  |  | The portal's own update (owner, 04-11-2026): checked against SHA256SUMS (or the sha256 given), unpacked into <work>/<tag> with <tag>.zip beside it, so install.ps1 records the build; the folder is emptied first. |
| `test_sources.py` | `test_download_errors` |  |  | Download errors. |
| `test_sources.py` | `test_wrong_top_folder` |  |  | Wrong top folder. |
| `test_sources.py` | `test_safe_extract_refuses_escapes_from_a_zip` |  |  | Safe extract refuses escapes from a zip. |
| `test_sources.py` | `test_prune_keeps_only_the_installed_release` |  |  | Prune keeps only the installed release. |
| `test_sources.py` | `test_is_installed` |  |  | Is installed. |
| `test_sources.py` | `test_records_round_trip` |  |  | Records round trip. |
| `test_sources.py` | `test_records_follow_an_app_renamed_in_the_suite` |  |  | A copy installed under an app's old key (ace-queues) is recorded under its new key (ace) with its tag's prefix renamed, so the portal neither asks for a reinstall nor offers the version it has as an update. |
| `test_sources.py` | `test_records_follow_an_app_renamed_twice` |  |  | demo-tool became dtool, then mtool: a record under either earlier key moves to mtool. |
| `test_state_dir.py` | `test_the_state_folder_is_the_portals_folder_in_the_suites` |  |  | The state folder is the portals folder in the suites. |
| `test_status.py` | `test_the_clock_reads_as_the_owner_wrote_it` |  |  | The clock reads as the owner wrote it. |
| `test_status.py` | `test_the_line_has_the_load_from_the_second_sample` |  |  | The line has the load from the second sample. |
| `test_status.py` | `test_the_gpu_load_is_the_busiest_engine_with_its_processes_summed` |  |  | As Task Manager's: two processes on the 3D engine add up, the copy engine is another engine. |
| `test_status.py` | `test_what_the_system_does_not_report_is_left_out` |  |  | What the system does not report is left out. |
| `test_status.py` | `test_the_engine_counters_have_no_rate_at_the_first_read` |  |  | The engine counters have no rate at the first read. |
| `test_status.py` | `test_the_readers_of_windows_answer_in_their_form` |  |  | GetSystemTimes and the temperatures, read from this machine: a value in its form, or None. |
| `test_status.py` | `test_the_cpus_temperature_comes_from_the_driver_itself` |  |  | Issue 313: the driver is asked directly at every sample, without its tool. |
| `test_status.py` | `test_the_clock_as_the_settings_set_it` |  |  | The Settings page's clock (owner, 05-11-2026): 12 or 24 hours, the seconds, the board's zone, CET or UTC. |
| `test_status.py` | `test_the_loads_without_the_clock` |  |  | The window samples the loads every 2 s and draws the clock every second: loads() is the line's first part. |
| `test_sysinfo.py` | `test_the_owners_board` |  |  | The owners board. |
| `test_sysinfo.py` | `test_two_gpus_a_sata_drive_and_a_usb_stick` |  |  | Two gpus a sata drive and a usb stick. |
| `test_sysinfo.py` | `test_the_screens_in_use` |  |  | The screens the desktop shows now get a row each, with the mode in use. |
| `test_sysinfo.py` | `test_a_fractional_scale_shows_the_screens_own_resolution` |  |  | Qt's size times 175 % is a pixel off: the size the screen runs at shows. |
| `test_sysinfo.py` | `test_only_the_sensors_that_read_show` |  |  | Only the sensors that read show. |
| `test_sysinfo.py` | `test_the_microcode_in_four_bytes_or_eight` |  |  | The microcode in four bytes or eight. |
| `test_sysinfo.py` | `test_the_clock_without_the_counters` |  |  | The clock without the counters. |
| `test_sysinfo.py` | `test_two_cards_of_one_kind_each_take_their_own_adapter` |  |  | Two cards of one kind each take their own adapter. |
| `test_sysinfo.py` | `test_wifi_and_an_adapter_without_a_link` |  |  | Wifi and an adapter without a link. |
| `test_sysinfo.py` | `test_two_controllers_of_one_name_are_told_apart` |  |  | Two controllers of one name are told apart. |
| `test_sysinfo.py` | `test_a_hubs_answer_about_a_port` |  |  | USB_NODE_CONNECTION_INFORMATION_EX: the port, the device's descriptor, its speed and whether one is there. |
| `test_sysinfo.py` | `test_the_fastest_core_counts_and_the_total_does_not` |  |  | The fastest core counts and the total does not. |
| `test_sysinfo.py` | `test_a_reader_that_fails_is_left_out` |  |  | A reader that fails is left out. |
| `test_sysinfo.py` | `test_nothing_reported_leaves_the_sections_out` |  |  | Nothing reported leaves the sections out. |
| `test_sysinfo.py` | `test_as_text` |  |  | As text. |
| `test_sysinfo.py` | `test_the_question_goes_to_powershell_and_a_failure_is_an_empty_answer` |  |  | The question goes to powershell and a failure is an empty answer. |
| `test_sysinfo.py` | `test_nothing_of_one_device_or_one_user_is_asked` |  |  | No serial number, no MAC or IP address, no host or user name in the question; a device's ID is cut down to its vendor and product numbers inside PowerShell. |
| `test_sysinfo.py` | `test_a_devices_bus_and_numbers_leave_its_address_behind` |  |  | The IDs of a DualShock 4 on Bluetooth, a mouse on Bluetooth LE and others, with a made-up address. |
| `test_sysinfo.py` | `test_this_machine_answers` |  |  | On Windows the machine itself is asked once; elsewhere nothing is started and the answer is empty. |
| `test_titles.py` | `test_a_title_is_one_line` |  |  | A title is one line. |
| `test_titles.py` | `test_a_long_title_is_caught` |  |  | A long title is caught. |
| `test_touchpad_and_raise.py` | `test_a_finger_moves_the_pointer_and_a_press_clicks` |  |  | A finger moves the pointer and a press clicks. |
| `test_touchpad_and_raise.py` | `test_the_pointer_goes_through_sendinput` |  |  | The moves of one report are one mouse input, a press or a release its own, and a mouse whose input Windows refused stops sending. |
| `test_touchpad_and_raise.py` | `test_the_pointer_sends_whole_pixels` |  |  | The pointer sends whole pixels. |
| `test_touchpad_and_raise.py` | `test_pygame_ces_touch_events_are_read_with_their_finger_id` |  |  | pygame-ce names the finger finger_id (a DualShock 4 on the owner's board, 05-11-2026: 'finger' crashed the reader at the first touch); the touchpad's press is SDL's button 20. |
| `test_touchpad_and_raise.py` | `test_the_portal_leaves_no_sdl_variables_for_the_apps_it_starts` |  |  | An app the portal opens, and Steam that app starts, must not get SDL's dummy drivers: Steam started with them crashed on every window (the owner's machine, 22-11-2026). |
| `test_tour.py` | `test_a_tour_that_cannot_be_played_says_so_once_and_closes` |  |  | A tour that cannot be played says so once and closes. |
| `test_tour.py` | `test_space_pauses_and_plays_on_and_does_not_close` |  |  | Space pauses and plays on and does not close. |
| `test_weather.py` | `test_a_search_lists_the_places_and_skips_a_broken_one` |  |  | A search lists the places and skips a broken one. |
| `test_weather.py` | `test_the_current_weather_and_its_symbol` |  |  | The current weather and its symbol. |
| `test_weather.py` | `test_a_place_is_kept_as_json` |  |  | A place is kept as json. |
| `test_weather.py` | `test_open_meteo_down_or_unreachable_says_so` |  |  | Open meteo down or unreachable says so. |
| `test_wiki_picture.py` | `test_an_older_version_for_the_update` |  |  | An older version for the update. |
| `test_wiki_picture.py` | `test_the_picture_shows_the_window_in_the_demo_state` |  |  | The picture shows the window in the demo state. |
| `test_wiki_picture.py` | `test_the_default_picture_is_the_one_the_wiki_shows` |  |  | The default picture is the one the wiki shows. |
| `test_window.py` | `test_board_test_first_without_uninstall` |  |  | Board test first without uninstall. |
| `test_window.py` | `test_every_app_has_its_icon` |  |  | Every app has its icon. |
| `test_window.py` | `test_the_quickfixes_are_tiles_of_their_own` |  |  | Win Quickfix: a tile per quickfix in System, none of its own (owner, 15-11-2026); each opens its quickfix, and the board warning names the quickfix that changes the board. |
| `test_window.py` | `test_a_quickfixes_tile_installs_its_app` |  |  | Reinstall on a quickfix's tile reinstalls Win Quickfix: one install, recorded under the app's key. |
| `test_window.py` | `test_open_menu_shows_each_window_icon` |  |  | An app opened two ways lists both, each with an icon: its own from LAUNCH_ICON_FILES, else the app's. |
| `test_window.py` | `test_an_app_without_an_icon_file_still_has_a_tile` |  |  | An app without an icon file still has a tile. |
| `test_window.py` | `test_short_names_drop_the_suite_prefix` |  |  | Short names drop the suite prefix. |
| `test_window.py` | `test_a_tile_opens_only_an_installed_program` |  |  | A tile opens only an installed program. |
| `test_window.py` | `test_icon_is_greyed_until_installed` |  |  | Icon is greyed until installed. |
| `test_window.py` | `test_an_app_that_changes_the_board_has_a_triangle` |  |  | An app that changes the board has a triangle. |
| `test_window.py` | `test_states_follow_detection_and_records` |  |  | States follow detection and records. |
| `test_window.py` | `test_board_test_has_only_reinstall` |  |  | With the arrow into a tray, as every app (owner, 14-10-2026), and the version it reinstalls. |
| `test_window.py` | `test_board_change_needs_confirmation` |  |  | Board change needs confirmation. |
| `test_window.py` | `test_no_warning_for_board_test` |  |  | No warning for board test. |
| `test_window.py` | `test_install_success_records_tag` |  |  | Install success records tag. |
| `test_window.py` | `test_failed_install_warns_and_records_nothing` |  |  | Failed install warns and records nothing. |
| `test_window.py` | `test_uninstall_forgets_release` |  |  | Uninstall forgets release. |
| `test_window.py` | `test_an_installer_that_does_not_end_can_be_abandoned` |  |  | An installer that does not end can be abandoned. |
| `test_window.py` | `test_ps_line_quotes_the_folder_and_checks_each_command` |  |  | Ps line quotes the folder and checks each command. |
| `test_window.py` | `test_orange_dot_and_count_for_updates` |  |  | Orange dot and count for updates. |
| `test_window.py` | `test_the_installed_line_counts_installed_of_listed` |  |  | Installed apps: installed / listed, a withdrawn app not counted (owner, 21-10-2026). |
| `test_window.py` | `test_install_all_updates_one_after_the_other` |  |  | Install all updates: one question for every app the notice names (owner, 21-10-2026), with the board warning when one changes the board; then one after the other, the next only when the one before ended (an installer still running holds the batch); one message at the end names those that failed. |
| `test_window.py` | `test_stop_waiting_ends_the_batch` |  |  | Stop waiting ends the batch. |
| `test_window.py` | `test_install_all_apps_is_a_symbol_that_fills_the_open_category` |  |  | Install all apps (owner, 26-10-2026; in the header since the tabs went, 01-11-2026, a big symbol since 05-11-2026, the number of apps of the open category not installed yet in its tooltip). |
| `test_window.py` | `test_no_updates_no_batch` |  |  | No updates no batch. |
| `test_window.py` | `test_updates_outside_the_suite` |  |  | The update's dot on the app's tile, and its name on hover (owner, 16-12-2026: no text on a tile). |
| `test_window.py` | `test_circular_arrow_and_count_for_reinstalls` |  |  | Circular arrow and count for reinstalls. |
| `test_window.py` | `test_not_installed_and_withdrawn_need_no_reinstall` |  |  | Not installed and withdrawn need no reinstall. |
| `test_window.py` | `test_local_build_banner` |  |  | Local build banner. |
| `test_window.py` | `test_the_portal_downloads_progress_reads_the_zip_coming_in` |  |  | The progress reads <tag>.zip.part, the file the download writes (sources.fetch_portal). |
| `test_window.py` | `test_newer_portal_release_is_offered` |  |  | The orange banner beside the category strip (owner, 04-11-2026, as the Windows Portable Suite's portal); a click on it updates the portal, as Y does. |
| `test_window.py` | `test_a_new_build_of_this_version_is_offered` |  |  | A release built again under the portal's own version (owner, 03-11-2026): offered when its zip's sha256 differs from the build this portal came from; not from a checkout, not for the same build. |
| `test_window.py` | `test_a_download_counts_its_megabytes` |  |  | The tile says how far a download is (owner, 03-11-2026: Downloading… for a 90 MB release looked like a hang): the part file's size, read every PROGRESS_MS while the job runs. |
| `test_window.py` | `test_the_exit_asks_nothing` |  |  | Escape (B) and the close symbol close the portal without a question (owner, 12-11-2026). |
| `test_window.py` | `test_another_app_can_ask_the_portal_to_close` |  |  | Win Game Benchmark before a series: no question, since core asks only while nothing runs. |
| `test_window.py` | `test_the_desktops_close_asks_only_while_something_runs` |  |  | The desktops close asks only while something runs. |
| `test_window.py` | `test_a_shortcut_starts_its_program` |  |  | The header's shortcuts (owner, 12-11-2026): the file manager, Steam, Discord, YouTube and Twitch in Brave Browser, GitHub, Windows' Bluetooth, network, sound and display settings, and Snipping Tool (owner, 02-12-2026). |
| `test_window.py` | `test_a_key_for_each_controller_action` |  |  | Steam's desktop layout turns a pad's buttons into keys (owner, 05-11-2026): U, S, K and M do what Y, ☰, R3 and X do, for the buttons it gives no key of their own. |
| `test_window.py` | `test_the_s_key_opens_the_settings` |  |  | The s key opens the settings. |
| `test_window.py` | `test_the_arrow_keys_move_between_a_questions_buttons` |  |  | With Steam's desktop layout a controller is the arrow keys and Enter: the portal's questions take them as they are. |
| `test_window.py` | `test_no_portal_offer_when_not_newer_or_offline` |  |  | No portal offer when not newer or offline. |
| `test_window.py` | `test_tiles_flow_in_file_order` |  |  | Tiles flow in file order. |
| `test_window.py` | `test_a_category_per_tab_in_order` |  |  | A category per tab in order. |
| `test_window.py` | `test_board_test_is_the_first_tile_on_sustainable` |  |  | Board Test is pinned as the first tile on Sustainable (owner, 20-10-2026). |
| `test_window.py` | `test_the_portal_always_opens_on_the_first_category` |  |  | Whatever category was open last (owner, 20-10-2026). |
| `test_window.py` | `test_a_line_of_the_notice_goes_to_the_tile_of_its_app` |  |  | A line of the notice goes to the tile of its app. |
| `test_window.py` | `test_the_development_tab_holds_only_the_dashboards_tile` |  |  | The Development tab (owner, 05-12-2026): one tile, Development Board, that starts Nexus Dashboard. |
| `test_window.py` | `test_the_dashboards_tile_without_its_start_menu_entry` |  |  | Without Nexus Dashboard's Start-menu entry the tile is gray, and a press says how to install it. |
| `test_window.py` | `test_the_dashboards_tile_opens_its_start_menu_entry` |  |  | With the Start-menu entry dev\dash\install.ps1 writes, a press opens it as Windows opens a shortcut, and lets the dashboard's window take the front. |
| `test_window.py` | `test_the_dashboard_that_cannot_be_opened_says_so` |  |  | The dashboard that cannot be opened says so. |
| `test_window.py` | `test_no_category_without_its_apps` |  |  | No category without its apps. |
| `test_window.py` | `test_portal_offer_names_the_app_updates` |  |  | Portal offer names the app updates. |
| `test_window.py` | `test_y_downloads_checks_and_installs_the_portal_then_restarts` |  |  | Y (or the banner) while a newer portal is out (owner, 04-11-2026, as the Windows Portable Suite's portal): its zip downloaded and checked, unpacked with the zip beside it (install.ps1 records the build), then the portal closes and PowerShell without a window runs its install.ps1 and starts the new portal. |
| `test_window.py` | `test_the_restart_line_runs_the_installer_after_the_portal_has_ended` |  |  | The restart line runs the installer after the portal has ended. |
| `test_window.py` | `test_the_portal_starts_again_after_its_update_also_when_that_failed` |  |  | The real PowerShell with a stand-in installer and portal: no window can say that it failed, so the file does. |
| `test_window.py` | `test_the_portal_says_once_that_its_update_failed` |  |  | The portal says once that its update failed. |
| `test_window.py` | `test_a_failed_install_shows_its_last_lines` |  |  | The installer has no window (owner, 31-12-2026), so the message has what it printed last. |
| `test_window.py` | `test_a_portal_update_that_fails_says_so` |  |  | A portal update that fails says so. |
| `test_window.py` | `test_first_start_asks_about_app_icons` |  |  | First start asks about app icons. |
| `test_window.py` | `test_keeping_the_icons` |  |  | Keeping the icons. |
| `test_window.py` | `test_no_question_without_app_icons` |  |  | No question without app icons. |
| `test_window.py` | `test_an_install_with_icons_off_removes_the_new_icon` |  |  | An install with icons off removes the new icon. |
| `test_window.py` | `test_a_shortcut_to_desktop_stays_with_icons_off` |  |  | A tile's menu puts one app on the Desktop (owner, 02-12-2026), apart from the "Icons on Desktop" pill: off, the portal leaves the shortcut. |
| `test_window.py` | `test_a_withdrawn_app_is_not_available` |  |  | A withdrawn app is not available. |
| `test_window.py` | `test_the_portal_removes_a_withdrawn_app` |  |  | The portal removes a withdrawn app. |
| `test_window.py` | `test_a_withdrawn_app_that_could_not_be_removed_stays_removable` |  |  | A withdrawn app that could not be removed stays removable. |
| `test_window.py` | `test_one_theme_for_every_app` |  |  | The theme pill shows the chosen theme; a click takes the next one, for every app; its tooltip says when it shows. |
| `test_window.py` | `test_the_header_is_an_apps_header_with_symbols` |  |  | The name from the left edge (owner, 04-12-2026: no icon), ☰ and the close symbol at the top right and the row of big symbols (owner, 05-11-2026, in place of the pills): Refresh, Sys info, Install all apps and Install all updates, then the shortcuts (owner, 12-11-2026): Files, Steam, Discord, YouTube, Twitch, GitHub, Bluetooth, Network, Volume, Screen and Screenshot (owner, 02-12-2026), what each does in its tooltip, between the wiki, the Portal Tour and the website and the changelog (owner, 02-12-2026). |
| `test_window.py` | `test_the_sys_info_symbol_opens_one_window_read_each_time` |  |  | Sys info (owner, 20-10-2026): a small window with what the system reports, read again each time it opens; Copy puts it on the clipboard as text. |
| `test_window.py` | `test_the_wallpaper` |  |  | A picture of at least 1920 x 1080 in 16:9 becomes the wallpaper (a WebP copy in the portal's state folder, owner 14-12-2026); another is refused, with the rules (owner, 20-10-2026). |
| `test_window.py` | `test_the_example_wallpaper` |  |  | The portal ships an example wallpaper (owner, 20-10-2026) and starts without a wallpaper (owner, 04-12-2026). |
| `test_window.py` | `test_a_webp_wallpaper_is_copied_as_it_is` |  |  | A WebP picture is copied as it is, not encoded again. |
| `test_window.py` | `test_the_wallpaper_without_webp` |  |  | A picture that cannot be written as WebP is copied as it is, and no half-written file stays. |
| `test_window.py` | `test_the_wallpapers_folder` |  |  | The portal makes Wallpapers in the Pictures folder with its two pictures in it (owner, 14-12-2026), once: a folder that is there already, or a picture deleted from it, stays as the user left it. |
| `test_window.py` | `test_the_wallpaper_picker` |  |  | The picker (owner, 14-12-2026): the folder's pictures one at a time, ◀ ▶ round the end, a picture that breaks the rules says why, a click asks Apply this wallpaper? |
| `test_window.py` | `test_an_empty_wallpapers_folder` |  |  | A wallpaper folder without pictures: the picker says where to put them, and nothing can be applied. |
| `test_window.py` | `test_the_wallpapers_transparency` |  |  | A slider in the Wallpaper pill's menu sets how much of the theme's color lies over the picture, while it moves and for the next start (owner, 20-10-2026): 60 % at first, as before, up to 90 %; off without a wallpaper. |
| `test_window.py` | `test_a_running_app_comes_to_the_front_without_a_second_warning` |  |  | Pressing the tile of an app that runs (behind the portal) starts it again, which asks it to show itself, and the portal lets it take the front each time. |
| `test_window.py` | `test_the_clock_pill_sets_the_hours_the_seconds_and_the_zone` |  |  | The clock pill sets the hours the seconds and the zone. |
| `test_window.py` | `test_the_status_is_one_line` |  |  | One line (owner, 02-12-2026): the weather first with a place chosen (its symbol, the place, the temperature and the sky), then the loads and the date and time; without a place it starts with the loads. |
| `test_window.py` | `test_the_weather_shows_once_a_place_is_chosen` |  |  | No place: no weather, nothing asked. |
| `test_window.py` | `test_a_click_on_the_weather_opens_its_forecast` |  |  | The place's forecast at yr.no in Brave Browser (owner, 02-12-2026); without Brave the portal says so. |
| `test_window.py` | `test_a_long_place_name_ends_in_an_ellipsis_on_its_pill` |  |  | A long place name ends in an ellipsis on its pill. |
| `test_window.py` | `test_the_touchpad_moves_the_pointer_only_while_the_portal_has_the_focus` |  |  | The touchpad moves the pointer only while the portal has the focus. |
| `test_window.py` | `test_the_touchpad_pill_steps_through_the_speeds` |  |  | The Touchpad pill (owner, 05-11-2026): a click for the next speed, at once and kept, round to the slowest. |
| `test_window.py` | `test_minimize_hides_the_portal_in_the_tray` |  |  | The minimize symbol (owner, 25-11-2026): the portal hides and its icon shows in the system tray; a click on that icon, or a second launch, brings the portal back as it was, and the tray icon goes. |
| `test_window.py` | `test_an_unexpected_error_while_preparing_frees_the_window` |  |  | An unexpected error while preparing frees the window. |

## tools

381 tests in 60 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_all_tests.py` | `test_the_list_is_written_from_the_tests` |  |  | The list is written from the tests. |
| `test_all_tests.py` | `test_the_cases_and_times_of_a_run_stay_until_the_next_one` |  |  | Written again without a run, the file keeps what a run gave it: only the tests themselves change it. |
| `test_all_tests.py` | `test_the_suites_list_is_its_tests` |  |  | ALL-TESTS.md is what tools/all_tests.py writes from the tests now: run it after a test is added, renamed or removed (Nexus Release Tool's Commit does). |
| `test_all_tests.py` | `test_the_wiki_shows_it_under_development` |  |  | The wiki shows it under development. |
| `test_app_logs.py` | `test_every_app_is_looked_at` |  |  | Every app is looked at. |
| `test_app_logs.py` | `test_it_starts_through_core` |  |  | It starts through core. |
| `test_app_logs.py` | `test_an_app_with_accounts_or_hosts_keeps_its_messages_out` |  |  | Their messages can hold an account, a code, a host or a user: core does not write those by itself. |
| `test_app_logs.py` | `test_no_error_is_dropped_without_a_word` |  |  | Owner, 31-12-2026: a real fault hid behind an except for everything. |
| `test_app_logs.py` | `test_it_writes_its_log` |  |  | It writes its log. |
| `test_app_tour.py` | `test_an_app_is_found_by_its_key_or_its_folder` |  |  | apps.toml lists the released apps; an app it does not list yet is found by its folder under apps/. |
| `test_app_tour.py` | `test_the_program_is_the_apps_one_package_or_the_one_asked_for` |  |  | The program is the apps one package or the one asked for. |
| `test_app_tour.py` | `test_the_video_is_named_after_the_app_in_the_videos_folder` |  |  | The folder is the one Windows knows (tour_frames.videos_folder()), never one written in code. |
| `test_app_tour.py` | `test_a_request_for_an_administrator_is_recognized` |  |  | A request for an administrator is recognized. |
| `test_app_tour.py` | `test_the_tour_refuses_what_asks_for_an_administrator` |  |  | The tour refuses what asks for an administrator. |
| `test_app_tour.py` | `test_every_settings_file_is_an_ini_in_the_home` |  |  | Also a QSettings in Qt's native format, which is the registry on Windows (workspace rule 37). |
| `test_app_tour.py` | `test_a_tooltip_becomes_one_short_caption` |  |  | A tooltip becomes one short caption. |
| `test_app_tour.py` | `test_the_chapter_is_the_apps_page_in_the_wiki` |  |  | The chapter is the apps page in the wiki. |
| `test_apply_design.py` | `test_the_mock_is_written_into_the_stylesheet_and_emptied` |  |  | The mock is written into the stylesheet and emptied. |
| `test_apply_design.py` | `test_an_empty_or_missing_mock_changes_nothing` |  |  | An empty or missing mock changes nothing. |
| `test_apply_design.py` | `test_main_names_the_files_it_wrote` |  |  | Main names the files it wrote. |
| `test_build_release.py` | `test_version_must_match` |  |  | Version must match. |
| `test_build_release.py` | `test_checkout_only_app_has_no_release` |  |  | An app with .checkout-only (Nexus Release Tool, Installer Tests) is never built: the marker is refused. |
| `test_build_release.py` | `test_the_portal_is_built_on_windows_only` |  |  | The portal is built on windows only. |
| `test_build_release.py` | `test_a_portal_with_required_apps_needs_their_releases` |  |  | A portal with required apps needs their releases. |
| `test_build_release.py` | `test_the_portal_bundles_its_required_apps` |  |  | The releases of check and quickfix go in bundled/<tag>/, each with the .complete file the portal's own downloads get, and the notes say they are installed with the portal. |
| `test_build_release.py` | `test_the_bundle_as_release_yml_downloads_it` |  |  | One folder with a folder per tag, as release.yml's gh release download leaves it. |
| `test_build_release.py` | `test_a_tampered_or_unsafe_bundle_is_refused` |  |  | A tampered or unsafe bundle is refused. |
| `test_build_release.py` | `test_the_portal_zip` |  |  | <tag>.zip unpacks into <tag>/ with program/ (Windows-Suite.exe beside _internal/), install.ps1, LICENSE and THIRD-PARTY-NOTICES.txt; the notes say how to install it in PowerShell. |
| `test_build_release.py` | `test_the_portal_zip_is_reproducible` |  |  | The portal zip is reproducible. |
| `test_build_release.py` | `test_latest_changes` |  |  | Latest changes. |
| `test_build_release.py` | `test_a_windows_apps_zip` |  |  | An app with install.ps1 is built as the portal is: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1, LICENSE, the notices and its wiki chapter as MANUAL.md. |
| `test_build_release.py` | `test_a_small_zip_holds_only_the_apps_own_files` |  |  | What is the app's stays in: its program, package, images, core, native module and base_library.zip. |
| `test_build_release.py` | `test_an_app_without_install_ps1_is_refused` |  |  | An app without install ps1 is refused. |
| `test_build_release.py` | `test_a_windows_app_is_built_on_windows_only` |  |  | A windows app is built on windows only. |
| `test_build_release.py` | `test_a_windows_app_needs_its_programs_name` |  |  | A windows app needs its programs name. |
| `test_build_release.py` | `test_a_package_that_loads_parts_of_itself_by_name_is_collected_whole` |  |  | paramiko goes in whole when the app's requirements name it (Win SFTP Manager), as SFTP Tools' own exe was built; an app without it gets tzdata only. |
| `test_build_release.py` | `test_an_apps_pinned_binaries_are_checked_and_taken_from_their_zip` |  |  | binaries.toml (Win PS Remote Play's SDL3.dll): the download is checked against its pin and kept, the file and its license come out of the zip, and an entry names all five fields. |
| `test_build_release.py` | `test_a_pinned_binary_that_is_no_zip_is_taken_as_it_is` |  |  | Win Quickfix's ViGEmBus setup: the download is the file, and its license is in the app's folder. |
| `test_build_release.py` | `test_binaries_from_a_checkout_go_where_the_app_looks` |  |  | --binaries <app> fetches to %LOCALAPPDATA%\bc250-windows-suite\build\<app id>; an app without a binaries.toml gets nothing. |
| `test_build_release.py` | `test_the_native_core_goes_in_as_a_hidden_import_at_the_apps_version` |  |  | An app with native/Cargo.toml (Win PS Remote Play): the module's name comes from its [lib] section, it is a hidden import, the pinned binaries go beside the modules, and the installed module must match the app. |
| `test_build_release.py` | `test_a_program_of_the_apps_own_is_built_with_cmake` |  |  | Win Game Benchmark's bc250bench.exe: configured and built out of the checkout. |
| `test_build_release.py` | `test_a_native_apps_zip_names_its_ffmpeg_and_its_binaries` |  |  | The zip of an app with a native core and a binaries.toml: the notices name the FFmpeg linked into the core and each pinned binary, and PyInstaller gets the module and the file. |
| `test_check_manifest.py` | `test_bump_level` |  |  | Bump level. |
| `test_check_manifest.py` | `test_unchanged_needs_nothing` |  |  | Unchanged needs nothing. |
| `test_check_manifest.py` | `test_portal_bump_at_least_app_bump` |  |  | Portal bump at least app bump. |
| `test_check_manifest.py` | `test_largest_app_bump_counts` |  |  | Largest app bump counts. |
| `test_check_manifest.py` | `test_bump_reads_a_manifest_with_an_earlier_category` |  |  | The last portal release may name a category that is gone now: the bump still counts. |
| `test_check_manifest.py` | `test_other_changes_need_a_patch_bump` |  |  | Other changes need a patch bump. |
| `test_check_manifest.py` | `test_added_app_needs_minor` |  |  | Added app needs minor. |
| `test_check_manifest.py` | `test_withdrawn_app_needs_minor` |  |  | Withdrawn app needs minor. |
| `test_check_manifest.py` | `test_app_moving_back_is_refused` |  |  | App moving back is refused. |
| `test_check_manifest.py` | `test_latest_portal_tag` |  |  | Latest portal tag. |
| `test_check_manifest.py` | `test_bump_is_counted_since_the_last_portal_release` |  |  | The owner's case of 17-10-2026: the push with the apps' releases carried the portal bump (1.12.0 -> 1.13.0), and the next push, with their checksums pinned, was asked for 1.13.1 against the last push. |
| `test_check_manifest.py` | `test_shipped_manifest_passes_without_required_tags` |  |  | Shipped manifest passes without required tags. |
| `test_check_manifest.py` | `test_wiki_board_box` |  |  | The box right after the chapter's title, its lines joined; none when the chapter opens with anything else. |
| `test_check_manifest.py` | `test_every_board_changing_app_says_what_it_changes` |  |  | An app marked changes_board has a board_change, and its wiki chapter opens with the same text in the box; an app not so marked has none (owner, 03-11-2026). |
| `test_check_manifest.py` | `test_shipped_manifest_and_wiki_say_what_each_app_changes` |  |  | Shipped manifest and wiki say what each app changes. |
| `test_check_manifest.py` | `test_every_app_needs_a_category` |  |  | Every app needs a category. |
| `test_check_manifest.py` | `test_no_checkout_tables` |  |  | The portal lists only released apps (owner, 27-10-2026): the tools that run from the checkout are started there, not from a Development tab. |
| `test_check_manifest.py` | `test_checkout_table_change_needs_a_patch_bump` |  |  | Checkout table change needs a patch bump. |
| `test_check_release_ps1.py` | `test_a_release_is_installed_marked_as_a_test_and_removed_again` |  |  | A release is installed marked as a test and removed again. |
| `test_check_release_ps1.py` | `test_a_release_that_does_not_match_its_checksum_is_not_installed` |  |  | A release that does not match its checksum is not installed. |
| `test_check_release_ps1.py` | `test_the_boards_own_install_is_saved_for_the_test_and_put_back` |  |  | The boards own install is saved for the test and put back. |
| `test_check_release_ps1.py` | `test_purge_only_goes_with_remove` |  |  | Purge only goes with remove. |
| `test_check_release_ps1.py` | `test_a_test_on_a_board_without_the_suite_and_remove` |  |  | A test on a board without the suite and remove. |
| `test_check_release_ps1.py` | `test_the_test_removes_itself_when_the_portal_closes` |  |  | The test removes itself when the portal closes. |
| `test_check_release_ps1.py` | `test_a_test_over_the_boards_own_install_puts_it_back_with_its_records` |  |  | A test over the boards own install puts it back with its records. |
| `test_check_release_ps1.py` | `test_a_mark_or_a_save_that_no_longer_names_the_entry_is_no_test` |  |  | A mark or a save that no longer names the entry is no test. |
| `test_check_release_ps1.py` | `test_remove_keeps_the_settings_and_purge_removes_them` |  |  | Remove keeps the settings and purge removes them. |
| `test_check_release_ps1.py` | `test_no_portal_only_an_app_remove_still_takes_what_the_apps_share` |  |  | No portal only an app remove still takes what the apps share. |
| `test_check_release_ps1.py` | `test_local_on_a_board_without_the_suite_leaves_nothing` |  |  | Local on a board without the suite leaves nothing. |
| `test_check_release_ps1.py` | `test_local_over_the_boards_own_install_puts_it_back` |  |  | Local over the boards own install puts it back. |
| `test_check_release_ps1.py` | `test_local_keep_keeps_what_the_portal_installed` |  |  | Local keep keeps what the portal installed. |
| `test_check_release_ps1.py` | `test_a_draft_is_downloaded_with_gh_verified_and_installed` |  |  | The device test of a release: without a tag, the draft of the portal\VERSION names. |
| `test_check_release_ps1.py` | `test_a_draft_that_is_not_there_is_reported` |  |  | A draft that is not there is reported. |
| `test_check_release_ps1.py` | `test_a_release_github_has_not_built_yet_is_reported` |  |  | No zip at the address and no draft either: the tag is not pushed, or the release workflow still runs. |
| `test_check_release_ps1.py` | `test_the_tag_defaults_to_the_version_of_the_portal` |  |  | The tag defaults to the version of the portal. |
| `test_check_release_ps1.py` | `test_an_unknown_mode_prints_the_usage` |  |  | An unknown mode prints the usage. |
| `test_check_versions.py` | `test_cargo_lock_entry_of_the_crate_itself` |  |  | Cargo lock entry of the crate itself. |
| `test_check_versions.py` | `test_copies_with_a_comment_are_read_and_odd_ones_reported` |  |  | Copies with a comment are read and odd ones reported. |
| `test_check_versions.py` | `test_the_suite_passes` |  |  | The suite passes. |
| `test_check_versions.py` | `test_core_the_portal_and_the_apps_not_dev` |  |  | The released folders have a VERSION; the development apps in dev/ have none and are not checked. |
| `test_check_versions.py` | `test_venvs_caches_and_tests_hold_no_copies` |  |  | Venvs caches and tests hold no copies. |
| `test_check_wiki.py` | `test_a_section_that_names_a_changed_file_is_listed` |  |  | A section that names a changed file is listed. |
| `test_check_wiki.py` | `test_a_section_that_changed_with_the_code_is_left_out` |  |  | A section that changed with the code is left out. |
| `test_check_wiki.py` | `test_a_test_or_a_changelog_is_no_reason` |  |  | A test or a changelog is no reason. |
| `test_check_wiki.py` | `test_a_comment_in_a_code_block_is_no_heading` |  |  | A comment in a code block is no heading. |
| `test_ci_local.py` | `test_every_job_of_ci_yml_and_every_matrix_entry` |  |  | Every job of ci yml and every matrix entry. |
| `test_ci_local.py` | `test_the_free_memory_limits_the_jobs_at_a_time` |  |  | Half the cores, fewer when the memory is short, never under two; a system that names no memory gets half. |
| `test_ci_local.py` | `test_a_job_that_compiles_runs_alone` |  |  | The native job starts a compiler per core; beside five other jobs one of them crashed for lack of memory. |
| `test_ci_local.py` | `test_the_installer_tests_run_in_a_copy_of_their_own` |  |  | The installers copy an app's folder, which went wrong when the app's tests wrote in it beside them (28-11-2026). |
| `test_ci_local.py` | `test_a_matrix_from_a_plan_job_is_read_by_running_it` |  |  | ci.yml's pytest matrix is the plan job's output (tools/ci_matrix.py, fromJSON): the plan job's steps run here and their $GITHUB_OUTPUT lines give the entries; the plan job itself is a job too. |
| `test_ci_local.py` | `test_a_job_the_plan_leaves_out_is_not_run_and_its_outputs_reach_the_steps` |  |  | ci.yml's plan job names what a push runs (tools/ci_matrix.py plan): a job whose if compares one of its outputs is skipped when it is false, as on GitHub, and a step reads an output as its text. |
| `test_ci_local.py` | `test_expressions_and_selection` |  |  | Expressions and selection. |
| `test_ci_local.py` | `test_requirement_files_follow_includes` |  |  | Requirement files follow includes. |
| `test_ci_local.py` | `test_ci_runs_for_every_branch_push_and_no_tag` |  |  | A push to a branch runs CI, a tag does not (tag-release.sh tags only a commit CI passed). |
| `test_ci_local.py` | `test_only_the_workflows_a_push_starts` |  |  | Without job names, the workflows GitHub starts for the push: ci.yml has no paths filter, so every push. |
| `test_ci_local.py` | `test_each_step_runs_in_the_shell_it_names` |  |  | As on GitHub's Windows runner: bash is Git's bash (not WSL's bash.exe on PATH), powershell is Windows PowerShell with errors that stop the step, and a step without a shell gets the job's default. |
| `test_ci_local.py` | `test_a_job_gets_the_module_path_of_a_new_session` |  |  | Started from the Microsoft Store's pwsh, ci_local.py had that pwsh's modules in PSModulePath, and Windows PowerShell loaded PowerShell 7's Utility: Get-FileHash was missing. |
| `test_ci_local.py` | `test_jobs_that_share_a_venv_run_pip_in_it_one_at_a_time` |  |  | Two jobs with the same requirements share a venv. |
| `test_ci_local.py` | `test_a_jobs_venv_is_made_from_the_python_its_setup_names` |  |  | CI's jobs run on Python 3.12: the job's venv is made from that version, found by the py launcher, and a missing one says how to install it. |
| `test_ci_local.py` | `test_one_run_at_a_time` |  |  | A second run waits while the first holds the lock (owner, 15-11-2026: two runs broke each other). |
| `test_ci_local.py` | `test_a_cache_is_a_hit_only_under_its_key` |  |  | A step that fills a cache (if: cache-hit != 'true') is skipped only when the folder was filled under the same key: when a file its hashFiles names changes, the step runs again, as on GitHub (owner, 20-11-2026: the native job found the FFmpeg of the build.sh before its version changed, and failed). |
| `test_ci_local.py` | `test_a_cached_folder_in_the_checkout_is_kept_between_runs` |  |  | A folder in the checkout that an actions/cache step names (native/target) outlives the copy, which every run makes new, while the key stays the same; another key starts it empty, as on GitHub (owner, 28-11-2026: cargo built every crate again in every run). |
| `test_ci_local.py` | `test_each_job_is_named_as_it_ends` |  |  | A job's line comes when the job ends, not after the jobs before it in the list (owner, 28-11-2026: a long job held back the lines of the jobs after it, and they came at once). |
| `test_ci_matrix.py` | `test_the_pytest_matrix_is_every_folder_with_tests` |  |  | The pytest matrix is every folder with tests. |
| `test_ci_matrix.py` | `test_the_suite_matches_its_workflow_and_the_layout_rule` |  |  | ci.yml reads its matrix from this tool, and the list is what tools/tests/test_layout.py wants: every folder with tests/, core, tools and dev/ among them. |
| `test_ci_matrix.py` | `test_every_test_of_nrt_runs_in_one_of_its_two_jobs` |  |  | Owner, 15-12-2026: dev/nrt's tests took five minutes in one job. |
| `test_ci_matrix.py` | `test_the_command_line` |  |  | The command line. |
| `test_ci_matrix.py` | `test_a_push_runs_the_jobs_of_what_it_changed` |  |  | One app: its tests and tools' (the repository's rules), and the installer tests that name it. |
| `test_ci_matrix.py` | `test_a_shared_file_is_the_change_of_every_folder_whose_tests_read_it` |  |  | The release commit pins apps.toml: the portal's tests, and those of the folders that read the manifest. |
| `test_ci_matrix.py` | `test_everything_when_the_change_is_not_known_or_every_job_stands_on_it` |  |  | Everything when the change is not known or every job stands on it. |
| `test_ci_matrix.py` | `test_the_plan_on_the_command_line` |  |  | The plan on the command line. |
| `test_ci_state.py` | `test_state_of_the_runs` |  |  | State of the runs. |
| `test_ci_state.py` | `test_waits_while_ci_runs_then_answers` |  |  | Waits while ci runs then answers. |
| `test_ci_state.py` | `test_gives_up_after_the_wait_and_reports_failure_at_once` |  |  | Gives up after the wait and reports failure at once. |
| `test_ci_state.py` | `test_a_commit_without_a_run_is_answered_within_minutes` |  |  | A suite's CI runs only when a push changes its paths (29-10-2026): a commit that has no run after the grace gets "none" then, with the reason, not after the whole wait; a run that appears in time is waited for. |
| `test_ci_state.py` | `test_unreachable_and_the_stub` |  |  | Unreachable and the stub. |
| `test_ci_state.py` | `test_a_suite_of_its_own_asks_for_its_own_workflow` |  |  | ci.yml by default (Nexus and the BC250 Windows Suite); --workflow another suite's CI (owner, 27-10-2026: one suite's CI never holds another suite's releases). |
| `test_ci_state.py` | `test_a_release_commit_is_answered_by_its_work_commit` |  |  | --release-commit (owner, 30-10-2026): a commit that only writes a release takes the CI of its parent, the work commit; one that changes more, or whose work commit has no run of the workflow, takes its own. |
| `test_ci_state.py` | `test_a_run_the_search_by_commit_misses_is_found_among_the_newest` |  |  | GitHub's search by commit can miss a run for a while (owner, 02-12-2026: two releases stopped at "none"): when it finds none, the workflow's newest runs are matched to the commit; when it finds some, nothing more. |
| `test_clean_caches.py` | `test_a_venv_goes_a_week_after_its_last_run` |  |  | A venv goes a week after its last run. |
| `test_clean_caches.py` | `test_a_venv_from_before_the_marks_is_marked_and_stays` |  |  | The first run removes nothing: a venv without a mark may be one a job uses. |
| `test_clean_caches.py` | `test_pytests_folders_go_after_a_day` |  |  | Pytests folders go after a day. |
| `test_clean_caches.py` | `test_a_scratch_folder_goes_when_nothing_in_it_changed_for_six_hours` |  |  | A session that still runs wrote to its folder lately: one new file keeps the whole folder. |
| `test_clean_caches.py` | `test_a_junction_is_never_followed_or_removed` |  |  | A junction (Windows' folder link, which needs no administrator) to a folder elsewhere is left alone. |
| `test_clean_caches.py` | `test_the_run_removes_what_it_found_and_a_dry_run_nothing` |  |  | The run removes what it found and a dry run nothing. |
| `test_clean_caches.py` | `test_images_without_a_name_go_in_the_podman_of_wsl` |  |  | The text check builds its image in WSL's podman: what a rebuilt image leaves is pruned there, and a dry run only counts it. |
| `test_color_words.py` | `test_a_word_is_stale_when_its_color_has_another_hue` |  |  | A word is stale when its color has another hue. |
| `test_color_words.py` | `test_a_color_word_is_found_but_a_name_in_code_is_not` |  |  | A color word is found but a name in code is not. |
| `test_color_words.py` | `test_only_the_texts_in_the_code_are_shown` |  |  | Only the texts in the code are shown. |
| `test_color_words.py` | `test_a_file_with_a_red_that_is_a_fact_is_there` |  |  | A file with a red that is a fact is there. |
| `test_color_words.py` | `test_the_theme_has_the_colors_the_words_stand_for` |  |  | The theme has the colors the words stand for. |
| `test_color_words.py` | `test_no_text_names_a_color_the_design_no_longer_draws` |  |  | No text names a color the design no longer draws. |
| `test_design_icons.py` | `test_every_file_the_listing_names_is_there` |  |  | Every file the listing names is there. |
| `test_design_icons.py` | `test_the_parts_come_from_the_repository` |  |  | The parts come from the repository. |
| `test_design_icons.py` | `test_a_symbol_and_a_style_icon_are_found_in_the_code` |  |  | A symbol and a style icon are found in the code. |
| `test_design_panel.py` | `test_only_while_serving` |  |  | Only while serving. |
| `test_design_panel.py` | `test_the_panel_names_the_files_of_each_wiki` |  |  | Copy CSS goes to the wiki's own stylesheet: the panel says which, as a path in the checkout. |
| `test_design_panel.py` | `test_the_address_is_relative_to_the_page` |  |  | The address is relative to the page. |
| `test_design_panel.py` | `test_the_mock_is_stored_and_returned` |  |  | The mock is stored and returned. |
| `test_design_panel.py` | `test_a_bad_post_changes_nothing` |  |  | A bad post changes nothing. |
| `test_design_panel.py` | `test_screens_shows_pc_laptop_and_handheld_sizes` |  |  | Screens shows pc laptop and handheld sizes. |
| `test_design_panel.py` | `test_merge_writes_the_values_in_place` |  |  | Only the values change: the layout, the comments and the rest of the file stay; the same variable under @media is not the panel's and stays; a key no rule defines is not in the keys returned. |
| `test_design_panel.py` | `test_the_panels_merge_is_pythons` |  |  | Copy stylesheet in the browser and tools/apply_design.py give the same file: the panel's topRules() and merged() run in Node.js on the fixture above, against merge() here. |
| `test_design_panel.py` | `test_the_panel_offers_both_copies` |  |  | The panel offers both copies. |
| `test_design_panel.py` | `test_the_panel_keeps_its_own_colours_and_sizes` |  |  | A mock changes the site's variables and Material scales rem: the panel uses neither. |
| `test_disclaimer.py` | `test_sets_the_text_and_fills_the_marker` |  |  | Sets the text and fills the marker. |
| `test_disclaimer.py` | `test_every_disclaimer_has_the_same_text` |  |  | Every Disclaimer section in the repository's Markdown is the hook's text (owner, 28-10-2026: all disclaimers look the same): the marker on a wiki's home page, written out word for word everywhere else. |
| `test_disclaimer.py` | `test_xbox_is_in_capitals` |  |  | XBOX is the official name (owner, 29-12-2026). |
| `test_disclaimer.py` | `test_every_wiki_uses_it` |  |  | Every wiki uses it. |
| `test_free_runners.py` | `test_every_job_runs_on_a_free_runner` |  |  | Every job runs on a free runner. |
| `test_free_runners.py` | `test_codeql_does_not_run_in_a_private_repository` |  |  | Codeql does not run in a private repository. |
| `test_hang_limit.py` | `test_test_sh_limits_every_run` |  |  | Test sh limits every run. |
| `test_hang_limit.py` | `test_ci_limits_every_pytest_step` |  |  | Ci limits every pytest step. |
| `test_hang_limit.py` | `test_a_workflow_tries_a_stalled_checkout_again` |  |  | git gives up on a connection that stands still, so actions/checkout can try again (it tries three times, up to 20 seconds apart). |
| `test_icons.py` | `test_every_program_has_its_icon` |  |  | Every program has its icon. |
| `test_icons.py` | `test_icon_copies_match_their_category` |  |  | Every copy in icons/categories.toml is its category's icon: run ../tools/sync_icons.py after changing icons/. |
| `test_icons.py` | `test_category_has_every_size` |  |  | WebP for Qt and the wiki; the 128 px one PNG, for menu entries, Steam and notifications. |
| `test_icons.py` | `test_every_app_icon_comes_from_a_category` |  |  | No app icon, portal tile or Big Picture category icon outside icons/categories.toml: one left there keeps an old icon. |
| `test_icons.py` | `test_portal_tabs_follow_the_icon_categories` |  |  | An app's tab in the portal (category in portal/apps.toml) is the category of its icon, and the portal knows every category of icons/ (owner, 27-10-2026: no development category; its development icon went with BC-250 Installer Tests to dev/itests on 02-11-2026, where it takes Nexus's). |
| `test_installer_tests.py` | `test_every_app_has_an_installer_test` |  |  | Every app has an installer test. |
| `test_installer_tests.py` | `test_every_portal_entry_and_checkout_tool_has_an_installer_test` |  |  | Every portal entry and checkout tool has an installer test. |
| `test_installer_tests.py` | `test_the_development_apps_with_a_start_menu_entry_have_an_installer` |  |  | Every development app has its installer: a Start-menu entry and a Desktop shortcut that start its run.ps1 in the checkout. |
| `test_installer_tests.py` | `test_every_installer_is_checked_with_nothing_installed` |  |  | not-installed.ps1 runs every installer it finds: the apps', the development apps' and the portal's. |
| `test_installer_tests.py` | `test_the_release_chain_is_tested` |  |  | release.ps1 builds an app's release, fetches it with the portal's Sources, refuses a tampered copy, and runs the install and uninstall commands of its apps.toml entry. |
| `test_installer_tests.py` | `test_the_released_board_test_knows_its_engine` |  |  | release.ps1 builds Win Board Test's release, reads the engine's checksum out of the built program and checks the released engine and a changed copy with the app's own check_engine(). |
| `test_installer_tests.py` | `test_powershell_reads_every_script` |  |  | Windows PowerShell parses every script of the suite, without running it: what CI's bash -n does for the .sh files. |
| `test_installer_tests.py` | `test_every_installer_test_is_for_something_that_exists` |  |  | Every installer test is for something that exists. |
| `test_installer_tests.py` | `test_ci_runs_every_installer_test` |  |  | CI's installers job runs the tools/installer-tests/*.ps1 its plan job names (tools/ci_matrix.py plan): every one it finds on a full run (stage 2, 04-11-2026: a new app's test runs without an edit to the workflow); no script is named in the workflow, except portal.ps1 on the portal's built zip. |
| `test_issue_templates.py` | `test_the_bug_reports_apps_are_the_manifests` |  |  | The bug reports apps are the manifests. |
| `test_large_popups.py` | `test_no_small_menu_message_or_hover_text` |  |  | No small menu message or hover text. |
| `test_large_popups.py` | `test_every_window_has_the_large_hover_text` |  |  | A FullWindow sets it itself. |
| `test_layout.py` | `test_packages_sit_at_the_app_root` |  |  | apps/<name>/<package>/__main__.py, never apps/<name>/<folder>/<package>/__main__.py. |
| `test_layout.py` | `test_every_app_has_a_package_and_images_at_its_root` |  |  | Every app has a package and images at its root. |
| `test_layout.py` | `test_escape_and_the_controller_work_in_every_app` |  |  | Each app that opens a window installs core's exit_keys. |
| `test_layout.py` | `test_every_app_has_an_installer_at_its_root` |  |  | Every app has an installer at its root. |
| `test_layout.py` | `test_installers_take_the_standard_options_and_refuse_an_administrator` |  |  | --no-desktop-shortcut, --uninstall, --uninstall --purge, --help; run as your own user, not as administrator. |
| `test_layout.py` | `test_the_suite_names_its_system` |  |  | The suite names its system. |
| `test_layout.py` | `test_the_tags_start_with_the_suites_prefix` |  |  | The suite's release tags are win-<app>-v<x.y.z> and win-portal-v<x.y.z> (owner, 15-11-2026): TAG_PREFIX says win-, every pin in apps.toml has it, and no app's key starts with it, so a tag names one app. |
| `test_layout.py` | `test_every_app_has_tests_and_ci_runs_them` |  |  | Every app has tests and ci runs them. |
| `test_layout.py` | `test_the_dev_venv_installs_every_test_folders_requirements` |  |  | requirements-dev.txt at the root, the one venv of ./test.sh and the wiki, takes in the requirements-dev.txt of every folder with tests/. |
| `test_layout.py` | `test_an_app_a_controller_works_carries_its_reader` |  |  | __main__.py gives the controller to the window (core's Keys or exit_keys.install), so requirements.txt names pygame-ce. |
| `test_make_design.py` | `test_design_is_up_to_date` |  |  | Design is up to date. |
| `test_make_design.py` | `test_a_text_sample_sits_on_the_backdrop_it_reads_on` |  |  | A text sample sits on the backdrop it reads on. |
| `test_make_design.py` | `test_a_translucent_colour_shows_over_a_checkerboard` |  |  | A translucent colour shows over a checkerboard. |
| `test_make_design.py` | `test_every_colour_of_the_wiki_and_the_website_is_listed` |  |  | Every colour of the wiki and the website is listed. |
| `test_make_design.py` | `test_unlisted_reports_both_directions` |  |  | Unlisted reports both directions. |
| `test_make_design.py` | `test_the_websites_part_has_its_rules_and_the_sizes_its_stylesheet_has` |  |  | The website's design is in DESIGN.md too (owner, 25-12-2026). |
| `test_make_design.py` | `test_every_design_to_use_again_is_where_the_list_says` |  |  | The website's drawings are kept for a new page (owner, 29-12-2026), so the list may not name one that is gone. |
| `test_make_design.py` | `test_check_lists_changed_and_unused_samples` |  |  | Check lists changed and unused samples. |
| `test_mkdocs_hooks.py` | `test_webp_copy_keeps_the_picture` |  |  | Webp copy keeps the picture. |
| `test_mkdocs_hooks.py` | `test_pages_point_at_the_copies_only` |  |  | Pages point at the copies only. |
| `test_mkdocs_hooks.py` | `test_only_pictures_a_page_names_are_converted` |  |  | Only pictures a page names are converted. |
| `test_mkdocs_hooks.py` | `test_every_app_chapter_shows_its_icon` |  |  | An app's chapter starts with the app's icon beside its heading (two chapters once lacked it). |
| `test_mkdocs_hooks.py` | `test_every_wiki_page_starts_with_an_icon_or_a_symbol` |  |  | Every page of the wiki starts with an app's icon or a symbol (a page-icon) above its heading (owner, 15-11-2026); the Home page starts with its pictures. |
| `test_mkdocs_hooks.py` | `test_the_home_page_shows_one_controller_that_fits_beside_the_board` |  |  | Owner, 15-12-2026: the brushed titanium controller, always; it no longer changes with each portal release. |
| `test_move_pin.py` | `test_xenia_takes_the_tag_its_commit_and_the_time` |  |  | Xenia takes the tag its commit and the time. |
| `test_move_pin.py` | `test_a_build_that_cannot_be_checked_is_refused` |  |  | A build that cannot be checked is refused. |
| `test_move_pin.py` | `test_kytyps5_takes_the_date_and_commit_of_the_latest_release` |  |  | Kytyps5 takes the date and commit of the latest release. |
| `test_move_pin.py` | `test_a_kytyps5_release_that_cannot_be_checked_is_refused` |  |  | A kytyps5 release that cannot be checked is refused. |
| `test_move_pin.py` | `test_rpcs3_reads_the_build_from_the_latest_binaries_release` |  |  | Rpcs3 reads the build from the latest binaries release. |
| `test_move_pin.py` | `test_vita3k_reads_the_commit_from_the_notes_and_leaves_semver` |  |  | Vita3k reads the commit from the notes and leaves semver. |
| `test_move_pin.py` | `test_pcsx2_takes_the_highest_version_nightlies_included` |  |  | Pcsx2 takes the highest version nightlies included. |
| `test_move_pin.py` | `test_ppsspp_and_shadps4` |  |  | Ppsspp and shadps4. |
| `test_move_pin.py` | `test_rewrite_keeps_the_comments_in_their_column` |  |  | Rewrite keeps the comments in their column. |
| `test_move_pin.py` | `test_every_apps_constants_can_be_rewritten` |  |  | Each emulator.py still has the constants its newest build sets, as plain values, and rewriting them with the values they have changes nothing. |
| `test_move_pin.py` | `test_the_file_names_asked_for_are_the_ones_each_app_downloads` |  |  | The names this tool asks GitHub for follow each emulator.py's own ASSET, which the app downloads. |
| `test_move_pin.py` | `test_move_writes_the_pin_and_the_changelog_and_names_what_is_left` |  |  | Move writes the pin and the changelog and names what is left. |
| `test_move_pin.py` | `test_main_needs_known_names` |  |  | Main needs known names. |
| `test_move_pin.py` | `test_ffmpeg_stays_on_its_branch` |  |  | Ffmpeg stays on its branch. |
| `test_move_pin.py` | `test_signed_by_reads_the_good_signatures_only` |  |  | Signed by reads the good signatures only. |
| `test_move_pin.py` | `test_a_tarball_whose_signature_fails_is_not_pinned` |  |  | A tarball whose signature fails is not pinned. |
| `test_move_pin.py` | `test_move_ffmpeg_writes_both_files_and_the_changelog` |  |  | Move ffmpeg writes both files and the changelog. |
| `test_move_pin.py` | `test_gpg_is_found_where_git_for_windows_keeps_it` |  |  | gpg is not on Windows' PATH; Git for Windows brings one in its usr\bin. |
| `test_move_pin.py` | `test_gpg_starts_no_agent_and_never_waits_forever` |  |  | Git for Windows' gpg can wait forever for the gpg-agent it starts. |
| `test_move_pin.py` | `test_move_speedtest_writes_the_script_and_the_changelog` |  |  | Move speedtest writes the script and the changelog. |
| `test_move_pin.py` | `test_speedtest_stays_without_a_windows_program` |  |  | Speedtest stays without a windows program. |
| `test_move_pin.py` | `test_install_speedtest_only_replaces_the_one_the_script_installed` |  |  | Install speedtest only replaces the one the script installed. |
| `test_move_requirement.py` | `test_the_new_cap_is_just_above_the_release` |  |  | The new cap is just above the release. |
| `test_move_requirement.py` | `test_a_less_or_equal_cap_is_refused` |  |  | A less or equal cap is refused. |
| `test_move_requirement.py` | `test_a_copy_is_the_requirement_written_out_whole` |  |  | A copy is the requirement written out whole. |
| `test_move_requirement.py` | `test_move_raises_the_caps_that_leave_the_release_out` |  |  | Move raises the caps that leave the release out. |
| `test_move_requirement.py` | `test_the_tests_of_what_changed` |  |  | The tests of what changed. |
| `test_move_requirement.py` | `test_a_failing_test_fails_the_move` |  |  | A failing test fails the move. |
| `test_move_requirement.py` | `test_without_a_venv_the_tests_do_not_pass` |  |  | Without a venv the tests do not pass. |
| `test_move_requirement.py` | `test_a_cap_that_cannot_be_rewritten_changes_no_file` |  |  | A cap that cannot be rewritten changes no file. |
| `test_move_requirement.py` | `test_main_needs_a_package_the_apps_require` |  |  | Main needs a package the apps require. |
| `test_move_requirement.py` | `test_the_requirements_are_read_from_the_portal_core_and_the_apps` |  |  | The requirements are read from the portal core and the apps. |
| `test_move_requirement.py` | `test_an_app_the_portal_does_not_list_has_its_name_from_the_catalog` |  |  | The suite's apps are not in the portal yet (their .standalone marker): Nexus Dependencies' catalog names them. |
| `test_move_requirement.py` | `test_a_cap_leaves_out_what_is_above_it` |  |  | A cap leaves out what is above it. |
| `test_move_requirement.py` | `test_pypi_latest_skips_pre_releases_and_yanked_files` |  |  | Pypi latest skips pre releases and yanked files. |
| `test_new_app.py` | `test_defaults` |  |  | Defaults. |
| `test_new_app.py` | `test_writes_the_app_and_lists_it_everywhere` |  |  | Writes the app and lists it everywhere. |
| `test_new_app.py` | `test_the_new_apps_own_tests_pass_with_core` |  |  | The template compiled but its window did not open, after core's card lost its icon: run the app's tests. |
| `test_new_app.py` | `test_names_are_the_owners` |  |  | Names are the owners. |
| `test_new_app.py` | `test_refusals` |  |  | Refusals. |
| `test_new_app.py` | `test_a_folder_without_a_portal_is_refused` |  |  | A folder without a portal is refused. |
| `test_new_app.py` | `test_the_help_names_the_steps` |  |  | The help names the steps. |
| `test_new_app.py` | `test_a_nav_by_category_gets_the_app_under_its_category_by_name` |  |  | The BC250 wiki lists the apps by category, by name in each: a new app's line goes where its name belongs. |
| `test_new_app.py` | `test_a_quote_mark_in_the_summary_is_escaped_between_quotes` |  |  | A summary with a quote mark (3.5") left apps.toml unreadable; in the wiki's text it stays as written. |
| `test_new_app.py` | `test_a_categorys_first_app_takes_the_place_of_coming_soon` |  |  | A category without apps says "Coming soon." under its heading, in the nav and on a page of its own: the first app takes the line's place, with the table's head where the page has a table. |
| `test_new_app.py` | `test_the_suites_first_app` |  |  | The suite's own pages while it has no app: the first one gets the tables with it, and its category's placeholder page goes. |
| `test_new_app.py` | `test_the_first_apps_requirements_go_after_the_tools` |  |  | The first apps requirements go after the tools. |
| `test_no_core_copies.py` | `test_no_copy_of_a_core_module` |  |  | No copy of a core module. |
| `test_no_core_copies.py` | `test_no_module_named_as_one_that_was_copied` |  |  | No module named as one that was copied. |
| `test_no_core_copies.py` | `test_own_modules_are_not_copies` |  |  | Own modules are not copies. |
| `test_no_window.py` | `test_a_background_command_shows_no_window` |  |  | A background command shows no window. |
| `test_no_window.py` | `test_what_is_left_out_is_still_there` |  |  | What is left out is still there. |
| `test_no_window.py` | `test_the_check_sees_each_kind_of_call` |  |  | The check sees each kind of call. |
| `test_picture_check.py` | `test_both_scripts_have_the_same_question_to_the_driver` |  |  | Both scripts have the same question to the driver. |
| `test_picture_check.py` | `test_the_picture_check_does_not_start_the_drivers_tool` |  |  | The picture check does not start the drivers tool. |
| `test_pin_app.py` | `test_pin_changes_only_that_app` |  |  | In the suite's own apps.toml, in both states it can have: a release fills in small_sha256. |
| `test_pin_app.py` | `test_pin_last_table_and_missing_app` |  |  | Pin last table and missing app. |
| `test_pin_app.py` | `test_pin_empties_the_checksum_of_the_small_zip` |  |  | It is the old release's: the portal would refuse the new one's small zip. |
| `test_pin_app.py` | `test_pin_adds_the_sha256_line_a_new_app_lacks` |  |  | A new app is listed with its first tag and no sha256 line until that release exists (apps.toml allows it): the pin adds the line after the tag, in its place, and leaves the rest alone. |
| `test_pin_app.py` | `test_main_writes_the_manifest` |  |  | A pin from the command line writes the tag and sha256 lines of portal/apps.toml. |
| `test_portal_icons.py` | `test_the_portal_tile_is_the_suites_icon` |  |  | portal.webp is the suite's own icon, by its pixels at 32 px as below; the other tiles are category icons (tests/test_icons.py). |
| `test_portal_icons.py` | `test_the_wiki_icon_is_the_portals` |  |  | The wiki's logo and favicon (docs/images/wiki-icon.*) are scaled copies of the portal's icon, so they are compared by their pixels at 32 px: they lagged once after the icon changed (seen 16-10-2026). |
| `test_portal_screenshot.py` | `test_the_picture_is_written_and_the_tool_exits_cleanly` |  |  | The tool deletes the window and the application itself, in order, once the picture is saved (03-11-2026: left to the interpreter's exit, the process crashed now and then on the wiki's runner after the picture was written). |
| `test_portal_tour_stamp.py` | `test_the_wikis_portal_tour_was_recorded_from_this_portal` |  |  | The wikis portal tour was recorded from this portal. |
| `test_portal_tour_stamp.py` | `test_the_fingerprint_follows_the_portal_but_not_its_version` |  |  | The fingerprint follows the portal but not its version. |
| `test_portal_tour_stamp.py` | `test_the_fingerprint_follows_the_tiles_but_not_the_pins` |  |  | New tiles need a new video (owner, 15-11-2026); a release, which only moves tags and checksums, does not. |
| `test_portal_tour_stamp.py` | `test_the_fingerprint_follows_cores_colors` |  |  | The portal draws core's colors (owner, 06-12-2026: red became orange in core's theme.py, and the video that said "a red dot" stayed current). |
| `test_private.py` | `test_no_user_name_on_the_screen_or_in_a_log` |  |  | No user name on the screen or in a log. |
| `test_private.py` | `test_what_is_left_out_is_still_there` |  |  | What is left out is still there. |
| `test_private.py` | `test_the_check_sees_a_path_and_a_log` |  |  | The check sees a path and a log. |
| `test_publish_release.py` | `test_a_new_release_is_published_with_its_tag_on_the_commit` |  |  | A new release is published with its tag on the commit. |
| `test_publish_release.py` | `test_an_app_release_is_never_latest` |  |  | An app release is never latest. |
| `test_publish_release.py` | `test_an_apps_small_zip_goes_up_with_it` |  |  | An apps small zip goes up with it. |
| `test_publish_release.py` | `test_a_draft_run_makes_a_draft` |  |  | A draft run makes a draft. |
| `test_publish_release.py` | `test_a_draft_there_already_is_made_anew` |  |  | A draft there already is made anew. |
| `test_publish_release.py` | `test_a_release_out_already_is_left_alone_by_a_draft_run` |  |  | A release out already is left alone by a draft run. |
| `test_publish_release.py` | `test_a_tag_pushed_again_uploads_the_assets_again` |  |  | A tag pushed again uploads the assets again. |
| `test_publish_release.py` | `test_the_zip_is_the_asset` |  |  | A release is a zip with its program (build_release.py), the portal's and an app's alike. |
| `test_qt_imports.py` | `test_core_is_found_and_its_instance_module_wants_qtnetwork` |  |  | The check reads something: core's single-instance module imports QtNetwork, and every app starts through it. |
| `test_qt_imports.py` | `test_every_conftest_imports_its_folders_pyqt6_modules_first` |  |  | Every conftest imports its folders pyqt6 modules first. |
| `test_qt_imports.py` | `test_no_conftest_imports_a_module_its_folder_never_uses` |  |  | No conftest imports a module its folder never uses. |
| `test_readme_badges.py` | `test_every_readme_has_its_badges` |  |  | Every readme has its badges. |
| `test_readme_website.py` | `test_the_main_readme_links_the_website_at_the_top` |  |  | The main readme links the website at the top. |
| `test_readme_website.py` | `test_the_portal_and_every_app_link_the_website` |  |  | The portal and every app link the website. |
| `test_readme_website.py` | `test_the_main_readme_ends_with_the_other_suites` |  |  | The main readme ends with the other suites. |
| `test_record_tour.py` | `test_a_recording_by_hand_goes_to_the_videos_folder` |  |  | A recording by hand goes to the videos folder. |
| `test_record_tour.py` | `test_the_release_recording_makes_only_the_wikis_copy` |  |  | The release recording makes only the wikis copy. |
| `test_record_tour.py` | `test_nrt_records_the_release_video_with_wiki_only` |  |  | Nrt records the release video with wiki only. |
| `test_record_tour.py` | `test_wiki_only_leaves_the_full_video_in_the_temporary_folder` |  |  | portal_tour.py --wiki-only: the full video goes to the tour's temporary folder, the wiki's copy is made from it before that folder goes, and OUT is not written. |
| `test_release_commit.py` | `test_a_release_commit_as_the_nexus_release_tool_writes_it` |  |  | A release commit as the nexus release tool writes it. |
| `test_release_commit.py` | `test_anything_more_is_not_a_release_commit` |  |  | Anything more is not a release commit. |
| `test_release_commit.py` | `test_a_changed_file_that_holds_no_version_copy` |  |  | A changed file that holds no version copy. |
| `test_release_commit.py` | `test_a_merge_or_an_unknown_parent_is_not` |  |  | A merge or an unknown parent is not. |
| `test_script_help.py` | `test_help_is_the_header_comment` |  |  | Help is the header comment. |
| `test_script_help.py` | `test_the_tools_scripts_print_their_header_as_help` |  |  | tools/*.sh with --help print the comment under the SPDX line, and do nothing else. |
| `test_script_help.py` | `test_the_release_and_tour_scripts_have_help` |  |  | The release and tour scripts have help. |
| `test_shared_files.py` | `test_the_installer_moves_the_program` |  |  | The installer moves the program. |
| `test_shared_files.py` | `test_every_app_pins_a_small_release` |  |  | Each app has the line; the release workflow fills it in beside sha256. |
| `test_spdx.py` | `test_every_text_file_opens_with_its_license_line` |  |  | Every text file opens with its license line. |
| `test_spdx.py` | `test_the_line_may_follow_a_shebang_or_front_matter` |  |  | The line may follow a shebang or front matter. |
| `test_stage.py` | `test_readme_and_wiki_follow_the_portal_stage` |  |  | Readme and wiki follow the portal stage. |
| `test_stage_app.py` | `test_stage_keeps_sources_and_drops_build_output` |  |  | Stage keeps sources and drops build output. |
| `test_stage_app.py` | `test_uses_core_stays_out_of_the_skipped_folders` |  |  | cargo's target is not walked: its folders come and go during a build, and one that was gone failed the walk. |
| `test_stage_app.py` | `test_an_app_that_checks_its_engine_gets_its_checksum` |  |  | Win Board Test runs its engine as administrator: the release records the engine's SHA-256 as staged, and the app refuses an engine without it (apps/check/board_test/integrity.py). |
| `test_stage_app.py` | `test_an_app_that_does_not_check_gets_no_checksum` |  |  | An app that does not check gets no checksum. |
| `test_start.py` | `test_it_starts_the_app_with_core_and_its_options` |  |  | It starts the app with core and its options. |
| `test_start.py` | `test_no_shortcut_starts_powershell` |  |  | A hidden PowerShell window shows its terminal for a moment. |
| `test_suite_release.py` | `test_a_tag_pushed_by_hand_is_that_release_published_at_once` |  |  | A tag pushed by hand is that release published at once. |
| `test_suite_release.py` | `test_a_nexus_release_brings_the_unreleased_pins_and_a_draft_portal` |  |  | A nexus release brings the unreleased pins and a draft portal. |
| `test_suite_release.py` | `test_a_run_started_again_pins_the_apps_a_run_before_released_but_never_pinned` |  |  | A run started again pins the apps a run before released but never pinned. |
| `test_suite_release.py` | `test_a_withdrawn_app_is_not_built` |  |  | A withdrawn app is not built. |
| `test_suite_release.py` | `test_a_portal_out_already_releases_nothing_but_apps_need_a_bump` |  |  | A portal out already releases nothing but apps need a bump. |
| `test_suite_release.py` | `test_only_the_portal_a_withdrawal_for_instance` |  |  | Only the portal a withdrawal for instance. |
| `test_suite_release.py` | `test_pin_sets_only_the_sha256_line_of_that_app` |  |  | Pin sets only the sha256 line of that app. |
| `test_suite_release.py` | `test_pin_sets_the_checksum_of_the_small_zip_too` |  |  | Pin sets the checksum of the small zip too. |
| `test_suite_release.py` | `test_pin_refuses_a_tag_the_manifest_does_not_pin` |  |  | Pin refuses a tag the manifest does not pin. |
| `test_suite_release.py` | `test_the_checksum_comes_from_the_releases_own_sha256sums` |  |  | The checksum comes from the releases own sha256sums. |
| `test_suite_release.py` | `test_pin_on_the_command_line` |  |  | Pin on the command line. |
| `test_suite_release.py` | `test_the_published_releases_come_from_one_listing` |  |  | One gh release list for the plan, not a gh release view per pinned app; a draft is not out. |
| `test_suite_release.py` | `test_without_a_whole_listing_the_tags_are_asked_one_by_one` |  |  | GitHub does not answer, answers something else, or the listing is full (a release could be missing from it, and would be built again): no set, so the plan asks tag by tag. |
| `test_suites.py` | `test_the_system_and_the_prefix` |  |  | The system and the prefix. |
| `test_suites.py` | `test_a_tag_names_its_app_and_version` |  |  | A tag names its app and version. |
| `test_suites.py` | `test_the_command_line` |  |  | This repository is the suite. |
| `test_sync_icons.py` | `test_category_icons_need_no_conversion` |  |  | Category icons need no conversion. |
| `test_sync_icons.py` | `test_an_image_by_another_name_becomes_every_size` |  |  | An image by another name becomes every size. |
| `test_sync_icons.py` | `test_an_image_named_by_its_size_replaces_only_that_size` |  |  | leaf-512.png becomes leaf-512.webp; a 128 px PNG at the wrong size is scaled in place; the rest stays. |
| `test_sync_icons.py` | `test_a_size_of_its_own_wins_over_the_whole_set` |  |  | A size of its own wins over the whole set. |
| `test_sync_icons.py` | `test_two_images_for_every_size_are_refused` |  |  | Two images for every size are refused. |
| `test_sync_icons.py` | `test_a_wide_image_is_refused` |  |  | A wide image is refused. |
| `test_sync_icons.py` | `test_from_converts_the_sizes_named_and_writes_the_copies` |  |  | From converts the sizes named and writes the copies. |
| `test_sync_icons.py` | `test_from_options_that_do_not_go_together_are_refused` |  |  | From options that do not go together are refused. |
| `test_sync_icons.py` | `test_root_picks_the_suite_and_one_without_category_icons_is_refused` |  |  | The default is the checkout; --root names a suite folder anywhere (tools/new_app.py). |
| `test_sync_icons.py` | `test_the_suite_is_in_step` |  |  | The suite is in step. |
| `test_sync_icons.py` | `test_check_lists_what_is_not_converted` |  |  | Check lists what is not converted. |
| `test_tag_release.py` | `test_refuses_a_bump_that_is_not_committed` |  |  | Refuses a bump that is not committed. |
| `test_tag_release.py` | `test_refuses_a_new_app_that_is_not_committed` |  |  | The owner's case of 29-10-2026: a shadps4-v0.1.0, staged but not committed, ended in a bare exit 128. |
| `test_tag_release.py` | `test_refuses_an_unpushed_bump_then_tags_the_pushed_one` |  |  | Refuses an unpushed bump then tags the pushed one. |
| `test_tag_release.py` | `test_checks_every_tag_before_tagging_any` |  |  | Checks every tag before tagging any. |
| `test_tag_release.py` | `test_tags_only_a_commit_ci_passed` |  |  | Tags only a commit ci passed. |
| `test_tag_release.py` | `test_a_portal_tag_waits_for_the_app_releases_it_pins` |  |  | The portal release that failed: tagged with an app release that was not tagged yet, pinned without sha256. |
| `test_tag_release.py` | `test_help_and_a_tag_without_the_prefix` |  |  | Help and a tag without the prefix. |
| `test_temp_logs.py` | `test_every_tool_with_a_temporary_home_is_looked_at` |  |  | Every tool with a temporary home is looked at. |
| `test_temp_logs.py` | `test_it_closes_the_log` |  |  | It closes the log. |
| `test_temp_logs.py` | `test_the_websites_stills_are_made_and_nothing_is_left` |  |  | The websites stills are made and nothing is left. |
| `test_text_check.py` | `test_a_long_hint_is_listed_and_a_short_one_is_not` |  |  | A long hint is listed and a short one is not. |
| `test_text_check.py` | `test_only_python_files_have_hints` |  |  | Only python files have hints. |
| `test_text_check.py` | `test_server_stop_ends_the_named_container_also_while_it_still_starts` |  |  | Server stop ends the named container also while it still starts. |
| `test_tour_frames.py` | `test_the_video_size_is_the_layout_times_its_multiple` |  |  | The video size is the layout times its multiple. |
| `test_tour_frames.py` | `test_the_home_is_a_temp_folder_with_one_screen_of_the_videos_size` |  |  | The home is a temp folder with one screen of the videos size. |
| `test_tour_frames.py` | `test_on_windows_the_users_folders_are_in_the_home` |  |  | What an app or the portal writes goes to the temporary home: %LOCALAPPDATA%, %APPDATA%, %TEMP% and the profile itself. |
| `test_tour_frames.py` | `test_a_windows_path_reaches_qt_without_its_drive` |  |  | Qt splits QT_QPA_PLATFORM at every colon: the colon after a drive letter would cut the path in two. |
| `test_tour_frames.py` | `test_the_videos_folder_is_the_one_windows_knows` |  |  | The videos folder is the one windows knows. |
| `test_tour_frames.py` | `test_the_window_fills_the_video` |  |  | The window fills the video. |
| `test_tour_frames.py` | `test_the_music_loops_under_the_picture_and_fades_out` |  |  | The music loops under the picture and fades out. |
| `test_tour_frames.py` | `test_the_sounds_the_voice_and_the_music_each_start_at_their_time` |  |  | The Portal Tour's sound: each cue at its second and volume, the music from the end of the welcome, quiet under the voice and faded out at the end, and a limiter over the sum. |
| `test_tour_frames.py` | `test_without_sound_the_video_is_only_copied` |  |  | Without sound the video is only copied. |
| `test_tour_frames.py` | `test_the_voice_says_a_few_words_as_written_for_it` |  |  | The voice says a few words as written for it. |
| `test_tour_frames.py` | `test_a_frame_goes_to_ffmpeg_without_the_rows_padding` |  |  | A frame goes to ffmpeg without the rows padding. |
| `test_tour_frames.py` | `test_a_crashed_ffmpeg_ends_the_recording_with_a_message` |  |  | A crashed ffmpeg ends the recording with a message. |
| `test_tour_frames.py` | `test_the_portals_signs_are_drawn_offscreen_with_windows_symbol_font` |  |  | The offscreen platform has no fallback font: ☰ in the portal's hints came out as "NO GLYPH" in the stills. |
| `test_tour_frames.py` | `test_no_symbol_font_adds_nothing` |  |  | No symbol font adds nothing. |
| `test_tour_sync.py` | `test_a_caption_with_its_picture_is_in_sync` |  |  | A caption with its picture is in sync. |
| `test_tour_sync.py` | `test_the_pointer_may_not_go_on_while_the_caption_before_is_spoken` |  |  | What the tour does before a say() belongs to the caption before it: say() waits, and so must the pointer. |
| `test_tour_sync.py` | `test_a_caption_is_not_cut_short` |  |  | A caption is not cut short. |
| `test_tour_sync.py` | `test_what_shows_a_caption_comes_while_it_is_spoken` |  |  | What shows a caption comes while it is spoken. |
| `test_tour_sync.py` | `test_a_tip_stays_until_its_caption_is_spoken` |  |  | A tip stays until its caption is spoken. |
| `test_tour_sync.py` | `test_a_part_without_a_caption_takes_its_time` |  |  | A part without a caption takes its time. |
| `test_tour_sync.py` | `test_the_pace_takes_its_time_by_the_word` |  |  | The pace takes its time by the word. |
| `test_tour_sync.py` | `test_the_portal_tour_is_in_sync_at_a_fast_and_a_slow_voice` |  |  | The real tour, run without recording. |
| `test_tour_sync.py` | `test_the_portal_tours_header_shows_the_sample_values` |  |  | The recording computer's load, time and batteries are not in the video (owner, 15-12-2026), also after a second, when the portal would read them again. |
| `test_tour_sync.py` | `test_the_browser_for_the_websites_picture_is_found_where_windows_has_it` |  |  | The browser for the websites picture is found where windows has it. |
| `test_wiki_apps.py` | `test_every_app_has_a_chapter_and_no_chapter_is_left_over` |  |  | Every app has a chapter and no chapter is left over. |
| `test_wiki_apps.py` | `test_the_overviews_list_exactly_the_apps` |  |  | The app overviews by each app's name; the home page links every app, by a name of its own. |
| `test_wiki_apps.py` | `test_the_navigation_and_the_readme_name_every_app` |  |  | The navigation and the readme name every app. |
| `test_wiki_apps.py` | `test_the_navigation_lists_the_apps_by_category_in_alphabetical_order` |  |  | A header per category under Apps, each with its apps by name; a category without an app says Coming soon. |
| `test_wiki_apps.py` | `test_the_install_page_names_a_portal_release` |  |  | The hook writes the newest published portal's tag where the page says {{ portal_tag }}. |
| `test_wiki_designs.py` | `test_there_is_the_wiki` |  |  | There is the wiki. |
| `test_wiki_designs.py` | `test_a_wiki_stands_on_its_own` |  |  | A wiki stands on its own. |
| `test_wiki_designs.py` | `test_no_stylesheet_is_shared` |  |  | No stylesheet is shared. |
| `test_wiki_designs.py` | `test_every_variable_is_labelled` |  |  | Every variable is labelled. |
| `test_wiki_designs.py` | `test_every_colour_is_a_variable` |  |  | A color written anywhere but in a variable could not be changed in the design panel. |
| `test_wiki_designs.py` | `test_the_header_has_variables_of_its_own` |  |  | The header's background and text are what the panel changes for the header, in each wiki: the text is the name beside the icon (the wiki) or the links alone (the Nexus page, whose icon carries the name). |
| `test_wiki_names.py` | `test_everything_the_wiki_names_is_there` |  |  | Everything the wiki names is there. |
| `test_wiki_names.py` | `test_a_gone_name_is_found` |  |  | A gone name is found. |
