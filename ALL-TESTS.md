<!-- SPDX-License-Identifier: GPL-3.0-or-later -->

# All tests (BC250 Windows Suite)

Every test of the suite, by test folder: the test file, the test, how many cases a parametrized test runs, the time it took when that was 0.1 s or more, and what it checks (its docstring's first sentence, else its name). `tools/all_tests.py` writes this page from the tests, and CI fails when it is not the list of the tests as they are. The cases and the times are of one local pytest run of each folder (`tools/all_tests.py --run`), without the container and package setup each CI job has first; a test added since has none yet.

1296 test functions (1296 cases counting the parametrized ones) in 14 test folders, and 15 installer tests.

## Summary

| Test folder | Files | Tests | Time |
|---|---|---|---|
| [core](#core) | 33 | 292 |  |
| [dev/dash](#devdash) | 6 | 53 |  |
| [dev/deps](#devdeps) | 6 | 107 |  |
| [dev/flight](#devflight) | 3 | 21 |  |
| [dev/garbage](#devgarbage) | 1 | 9 |  |
| [dev/itests](#devitests) | 1 | 15 |  |
| [dev/marketing](#devmarketing) | 2 | 31 |  |
| [dev/nrt](#devnrt) | 4 | 136 |  |
| [dev/sounds](#devsounds) | 3 | 24 |  |
| [dev/studio](#devstudio) | 6 | 65 |  |
| [dev/text](#devtext) | 5 | 44 |  |
| [dev/textcheck](#devtextcheck) | 2 | 19 |  |
| [portal](#portal) | 18 | 234 |  |
| [tools](#tools) | 43 | 246 |  |
| **All** | | **1296** | **0 s** |

The pytest runs together take the time above. The rest of a local CI run is the setup of each job (a container, Python 3.12 and the job's own packages, once per test folder) and the jobs that are not pytest: the installer tests, the shell checks (shellcheck), the native build (FFmpeg) and the wiki. A push runs the jobs of what it changed, not all of them.

## Installer tests

`tools/installer-tests/`, one per app and the portal; CI runs the ones of what a push changed, side by side.

| Script | What it checks |
|---|---|
| `dash.sh` | Exercise dev/dash/install.sh, Nexus Dashboard for Windows's installer. |
| `deps.sh` | Exercise dev/deps/install.sh, Nexus Dependencies' installer. |
| `flight.sh` | Exercise dev/flight/install.sh, Nexus Flight Recorder's installer. |
| `garbage.sh` | Exercise dev/garbage/install.sh, Nexus Garbage Remover's installer. |
| `itests.sh` | Exercise dev/itests/install.sh, Nexus Installer Tests's installer. |
| `marketing.sh` | Exercise dev/marketing/install.sh, Nexus Marketing for Windows's installer. |
| `not-installed.sh` | Every app's installer and the portal's, with --uninstall and with --uninstall --purge, on a computer where nothing of them is installed. |
| `nrt.sh` | Exercise dev/nrt/install.sh (and tools/nrt.sh, which forwards to it). |
| `portal.sh` | Exercise portal/install.sh. |
| `release-check.sh` | tools/check-release.sh. |
| `release.sh` | End to end from release tarballs. |
| `sounds.sh` | Exercise dev/sounds/install.sh, Nexus Sound Lab's installer. |
| `studio.sh` | Exercise dev/studio/install.sh, Nexus Remix Studio's installer. |
| `text.sh` | Exercise dev/text/install.sh, Nexus TTS's installer. |
| `textcheck.sh` | Exercise dev/textcheck/install.sh, Nexus Text Check for Windows's installer. |

## core

292 tests in 33 files.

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
| `test_applog.py` | `test_the_file_on_windows_is_in_the_suites_folder` |  |  | The file on windows is in the suites folder. |
| `test_applog.py` | `test_the_file_and_its_lines` |  |  | The file and its lines. |
| `test_applog.py` | `test_an_uncaught_error_is_logged` |  |  | An uncaught error is logged. |
| `test_applog.py` | `test_without_a_folder_the_log_goes_to_stderr` |  |  | Without a folder the log goes to stderr. |
| `test_applog.py` | `test_a_private_log_masks_the_users_folders` |  |  | private=True (owner, 29-10-2026): no user name in a line. |
| `test_applog.py` | `test_clear_empties_the_log_and_the_older_ones` |  |  | Clear logs (owner, 18-11-2026): the file emptied while it stays the app's log, the older ones removed. |
| `test_builds.py` | `test_builds_side_by_side` |  |  | Builds side by side. |
| `test_builds.py` | `test_a_build_older_than_build_json` |  |  | A folder an earlier version of a manager installed, without build.json: a build all the same. |
| `test_builds.py` | `test_a_different_file_changes_nothing` |  |  | A different file changes nothing. |
| `test_builds.py` | `test_download_errors` |  |  | Download errors. |
| `test_builds.py` | `test_a_zip_unpacked` |  |  | A zip unpacked. |
| `test_builds.py` | `test_replaced_by_its_own_size` |  |  | Replaced by its own size. |
| `test_builds.py` | `test_a_custom_build` |  |  | A custom build. |
| `test_builds.py` | `test_the_list_from_github` |  |  | The list from github. |
| `test_builds.py` | `test_the_latest_release_and_merging` |  |  | The latest release and merging. |
| `test_builds.py` | `test_the_version_pill_menu` |  |  | The version pill menu. |
| `test_builds.py` | `test_the_version_manager` |  |  | The version manager. |
| `test_builds.py` | `test_the_version_manager_says_what_went_wrong` |  |  | The version manager says what went wrong. |
| `test_builds.py` | `test_the_version_manager_after_an_unexpected_error` |  |  | The version manager after an unexpected error. |
| `test_builds.py` | `test_a_custom_build_in_the_version_manager` |  |  | A custom build in the version manager. |
| `test_card.py` | `test_card_has_the_symbols_in_the_title_row_and_no_pill_there` |  |  | Card has the symbols in the title row and no pill there. |
| `test_card.py` | `test_card_rows_hold_five_even_places_and_give_the_width` |  |  | Card rows hold five even places and give the width. |
| `test_covers.py` | `test_the_key_and_the_pictures_on_windows` |  |  | The key and the pictures on windows. |
| `test_covers.py` | `test_the_key_for_the_whole_suite` |  |  | The key for the whole suite. |
| `test_covers.py` | `test_the_key_dialog` |  |  | The key dialog. |
| `test_covers.py` | `test_names_and_titles` |  |  | Names and titles. |
| `test_covers.py` | `test_the_exact_name_else_the_first_found` |  |  | The exact name else the first found. |
| `test_covers.py` | `test_the_picture_with_the_highest_score_of_the_kinds_kept` |  |  | The picture with the highest score of the kinds kept. |
| `test_covers.py` | `test_pictures_are_kept_and_not_asked_for_again` |  |  | Pictures are kept and not asked for again. |
| `test_covers.py` | `test_only_the_kinds_asked_for` |  |  | Only the kinds asked for. |
| `test_covers.py` | `test_a_game_with_no_pictures_is_not_asked_for_again` |  |  | A game with no pictures is not asked for again. |
| `test_covers.py` | `test_no_lookup_after_a_refused_key_or_no_network` |  |  | No lookup after a refused key or no network. |
| `test_covers.py` | `test_a_picture_that_does_not_download_is_asked_for_again` |  |  | A picture that does not download is asked for again. |
| `test_covers.py` | `test_the_pictures_fitted_to_steams_sizes` |  |  | The pictures fitted to steams sizes. |
| `test_drives.py` | `test_removable_drives_are_the_mount_points_under_the_media_folders` |  |  | udisks mounts a drive at /run/media/<user>/<drive>, Bazzite's media-automount at /run/media/system/<drive> (media-automount links to it): each mount point once, a plain folder never, a missing root skipped. |
| `test_drives.py` | `test_game_folders_are_made_and_found` |  |  | Game folders are made and found. |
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
| `test_exit_keys.py` | `test_install_gives_the_app_its_exit_keys` |  |  | Install gives the app its exit keys. |
| `test_exit_keys.py` | `test_the_dpad_moves_the_focus_to_the_nearest_control` |  |  | The dpad moves the focus to the nearest control. |
| `test_exit_keys.py` | `test_a_held_direction_repeats_and_the_stick_moves_too` |  |  | A held direction repeats and the stick moves too. |
| `test_exit_keys.py` | `test_in_a_list_the_dpad_goes_through_the_rows_then_leaves_it` |  |  | In a list the dpad goes through the rows then leaves it. |
| `test_exit_keys.py` | `test_a_presses_a_button_and_checks_a_box` |  |  | A presses a button and checks a box. |
| `test_exit_keys.py` | `test_lb_and_rb_change_the_tab_and_pass_over_a_tab_that_acts` |  |  | Lb and rb change the tab and pass over a tab that acts. |
| `test_exit_keys.py` | `test_the_touchpad_moves_the_pointer_and_clicks` |  |  | The touchpad moves the pointer and clicks. |
| `test_exit_keys.py` | `test_the_controller_does_nothing_without_the_focus_or_right_after_it_came` |  |  | The controller does nothing without the focus or right after it came. |
| `test_exit_keys.py` | `test_the_portals_touchpad_speed_is_read_from_its_settings` |  |  | The portals touchpad speed is read from its settings. |
| `test_gamelog.py` | `test_the_game_by_its_path_or_by_its_title` |  |  | The game by its path or by its title. |
| `test_gamelog.py` | `test_an_error_report_is_an_error_as_a_whole` |  |  | KytyPS5-Native's error report: its "--- Error ---" line, the error and the source line that ends it are ERROR; the build before it and the lines after it keep their own level. |
| `test_gamelog.py` | `test_what_the_emulator_prints_gets_a_level` |  |  | What the emulator prints gets a level. |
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
| `test_gone.py` | `test_the_desktop_message_names_the_file_and_what_to_do` |  |  | The desktop message names the file and what to do. |
| `test_instance.py` | `test_server_name_is_per_app_and_user` |  |  | Server name is per app and user. |
| `test_instance.py` | `test_nobody_running` |  |  | Nobody running. |
| `test_instance.py` | `test_forward_reaches_listener` |  |  | Forward reaches listener. |
| `test_instance.py` | `test_second_launch_raises_the_window` |  |  | Second launch raises the window. |
| `test_instance.py` | `test_launch_without_arguments_sends_the_plain_show_request` |  |  | Launch without arguments sends the plain show request. |
| `test_instance.py` | `test_second_launch_hands_over_its_arguments` |  |  | Second launch hands over its arguments. |
| `test_instance.py` | `test_arguments_without_a_handler_or_malformed_only_show` |  |  | Arguments without a handler or malformed only show. |
| `test_instance.py` | `test_first_launch_takes_the_lock` |  |  | First launch takes the lock. |
| `test_instance.py` | `test_launch_during_startup_waits_instead_of_opening_a_second_window` |  |  | Launch during startup waits instead of opening a second window. |
| `test_keep.py` | `test_every_row_starts_as_delete_and_a_turns_it_to_keep_and_back` |  |  | Every row starts as delete and a turns it to keep and back. |
| `test_keep.py` | `test_rows_say_the_mark_what_it_is_and_the_size` |  |  | Rows say the mark what it is and the size. |
| `test_keep.py` | `test_sizes_read_as_a_person_reads_them` |  |  | Sizes read as a person reads them. |
| `test_keep.py` | `test_a_missing_path_has_no_size` |  |  | A missing path has no size. |
| `test_keep.py` | `test_delete_takes_files_and_folders_read_only_ones_too` |  |  | Delete takes files and folders read only ones too. |
| `test_keep_dialog.py` | `test_the_rows_and_their_marks` |  |  | The rows and their marks. |
| `test_log_page.py` | `test_the_apps_log_first_then_the_emulators` |  |  | The apps log first then the emulators. |
| `test_log_page.py` | `test_clear_empties_the_log_shown` |  |  | Clear empties the log shown. |
| `test_log_page.py` | `test_without_an_emulator_log_yet` |  |  | Without an emulator log yet. |
| `test_nexus.py` | `test_amsterdam_time_is_cet_in_winter_and_cest_in_summer` |  |  | Amsterdam time is cet in winter and cest in summer. |
| `test_nexus.py` | `test_the_stamp_names_the_commit_and_its_time` |  |  | The stamp names the commit and its time. |
| `test_nexus.py` | `test_the_header_shows_the_stamp_without_a_version` |  |  | The header shows the stamp without a version. |
| `test_platform.py` | `test_terminal_command_plain_keeps_window_open` |  |  | Terminal command plain keeps window open. |
| `test_platform.py` | `test_terminal_command_exit_file_covers_whole_command` |  |  | Terminal command exit file covers whole command. |
| `test_platform.py` | `test_terminal_command_on_error_pauses_only_after_a_failure` |  |  | keep_open="on_error" (owner, 26-10-2026): the window of a command that ended well closes by itself, one with an error waits for Enter; the exit file gets the status either way. |
| `test_platform.py` | `test_on_error_runs_the_pause_only_on_a_failure` |  |  | On error runs the pause only on a failure. |
| `test_platform.py` | `test_exit_file_gets_the_status` |  |  | Exit file gets the status. |
| `test_platform.py` | `test_no_terminal_raises` |  |  | No terminal raises. |
| `test_platform.py` | `test_terminal_preference_and_argv` |  |  | Terminal preference and argv. |
| `test_platform.py` | `test_expand_and_xdg` |  |  | Expand and xdg. |
| `test_platform.py` | `test_the_suites_folders_on_windows` |  |  | The suites folders on windows. |
| `test_platform.py` | `test_an_apps_folder_is_in_the_suites_on_windows` |  |  | Workspace rule 52: on Windows an app writes only into the suite's folders. |
| `test_platform.py` | `test_the_old_folders_stay_where_they_were_on_windows` |  |  | data_home() and config_home() are the Linux side's, on Windows too. |
| `test_platform.py` | `test_the_suites_folders_on_linux` |  |  | The suites folders on linux. |
| `test_platform.py` | `test_a_long_user_name_stays_within_the_path_budget` |  |  | Windows' 260 characters (long paths are off on most machines): the suite folder under a 20-character user name, with a venv holding PyQt6's deepest file, stays under PATH_BUDGET. |
| `test_platform.py` | `test_open_path_on_windows` |  |  | Open path on windows. |
| `test_platform.py` | `test_open_path_elsewhere_is_xdg_open` |  |  | Open path elsewhere is xdg open. |
| `test_platform.py` | `test_show_in_folder` |  |  | A saved screenshot shows itself (owner, 06-11-2026): Explorer with the file selected on Windows; elsewhere the file manager over D-Bus, else the folder with xdg-open. |
| `test_platform.py` | `test_powershell_command` |  |  | Powershell command. |
| `test_platform.py` | `test_powershell_argv_carries_the_script_encoded` |  |  | Powershell argv carries the script encoded. |
| `test_platform.py` | `test_launch_in_terminal_on_windows_opens_powershell` |  |  | Launch in terminal on windows opens powershell. |
| `test_platform.py` | `test_a_shortcut_is_windows` |  |  | A shortcut is windows. |
| `test_platform.py` | `test_powershell_reports_the_status` |  |  | The last program's exit code, 1 for PowerShell's own error, in the exit file (a quote in its path too). |
| `test_platform.py` | `test_make_shortcut_writes_a_link` |  |  | Make shortcut writes a link. |
| `test_platform.py` | `test_private_writes_the_users_folders_by_their_variable` |  |  | The privacy rule (owner, 29-10-2026: a folder on the screen showed the user's name): the user's folders as %LOCALAPPDATA%, %APPDATA% and %USERPROFILE% on Windows, ~ elsewhere, wherever they are in the text. |
| `test_platform.py` | `test_a_program_started_outside_the_bundle_misses_its_dlls` |  |  | Windows itself: a child process finds a DLL by name in its parent's DLL directory, and not when it starts within outside_bundle(). |
| `test_platform.py` | `test_the_touch_keyboard_is_windows_only_and_needs_its_host` |  |  | R3's touch keyboard (owner, 31-10-2026): elsewhere, or on a Windows without TabTip.exe, an OSError that says why; the host is started with Windows' shell. |
| `test_platform.py` | `test_a_window_and_its_monitor_as_windows_has_them` |  |  | window_rect, monitor_rect and fill_monitor, as WindowManager places a window, and built_in_screens, the device's own screen by its connection (owner, 07-11-2026): Windows' own answers; elsewhere an OSError that says why. |
| `test_platform.py` | `test_notify_sends_through_notify_send_or_says_it_cannot` |  |  | A desktop notification is notify-send's, with the app's name and an icon; without notify-send, False. |
| `test_processes.py` | `test_find_leaves_out_zombies_and_other_programs` |  |  | Find leaves out zombies and other programs. |
| `test_processes.py` | `test_find_reads_a_name_with_spaces_and_brackets` |  |  | Find reads a name with spaces and brackets. |
| `test_processes.py` | `test_end_kills_the_program_and_everything_under_it_children_first` |  |  | An AppImage's own process stays while the program it unpacked runs under it: both end. |
| `test_processes.py` | `test_end_passes_over_a_process_that_is_gone_or_not_ours` |  |  | End passes over a process that is gone or not ours. |
| `test_processes.py` | `test_end_of_nothing_sends_nothing` |  |  | End of nothing sends nothing. |
| `test_processes.py` | `test_start_runs_in_a_scope_of_its_own_with_nothing_as_input` |  |  | Start runs in a scope of its own with nothing as input. |
| `test_processes.py` | `test_start_without_systemd_run_starts_the_command_itself` |  |  | Start without systemd run starts the command itself. |
| `test_recording.py` | `test_the_games_window_is_the_largest_of_its_class` |  |  | The games window is the largest of its class. |
| `test_recording.py` | `test_no_window_without_the_program_or_xwininfo` |  |  | No window without the program or xwininfo. |
| `test_recording.py` | `test_the_sound_source_is_the_default_outputs_monitor` |  |  | The sound source is the default outputs monitor. |
| `test_recording.py` | `test_the_videos_folder` |  |  | The videos folder. |
| `test_recording.py` | `test_the_name_is_the_title_the_date_and_the_time` |  |  | The name is the title the date and the time. |
| `test_recording.py` | `test_the_ffmpeg_line_with_and_without_sound` |  |  | The ffmpeg line with and without sound. |
| `test_recording.py` | `test_start_leaves_a_shell_that_watches_the_game_and_a_state_file` |  |  | Start leaves a shell that watches the game and a state file. |
| `test_recording.py` | `test_the_shell_stops_ffmpeg_when_the_game_is_gone_and_marks_it_first_to_go` |  |  | The script's lines, as the board ran them (01-12-2026): the real thing is tried there, not here. |
| `test_recording.py` | `test_start_says_what_is_missing` |  |  | Start says what is missing. |
| `test_recording.py` | `test_no_recording_is_active_without_its_shell` |  |  | No recording is active without its shell. |
| `test_recording.py` | `test_stop_lets_ffmpeg_close_the_file` |  |  | Stop lets ffmpeg close the file. |
| `test_recording.py` | `test_stop_ends_a_recording_that_does_not_listen` |  |  | Stop ends a recording that does not listen. |
| `test_recording.py` | `test_stop_removes_a_state_file_left_behind` |  |  | Stop removes a state file left behind. |
| `test_recording.py` | `test_saved_and_what_ffmpeg_said` |  |  | Saved and what ffmpeg said. |
| `test_recording.py` | `test_the_state_file_is_in_the_sessions_runtime_folder` |  |  | The state file is in the sessions runtime folder. |
| `test_recording.py` | `test_a_video_that_was_cut_off_gets_its_length_and_is_said` |  |  | ffmpeg killed while it records (as the kernel does when memory runs out): the shell copies the video with ffmpeg, the copy takes its place and a notification names the video without its folder. |
| `test_recording.py` | `test_a_video_that_cannot_be_copied_stays_as_it_is` |  |  | A video that cannot be copied stays as it is. |
| `test_recording.py` | `test_a_recording_that_closed_its_file_is_left_alone` |  |  | ffmpeg ends with 255 after SIGINT and with 0 by itself: no copy and no notification. |
| `test_recording.py` | `test_the_screenshot_is_one_frame_of_the_window` |  |  | The screenshot is one frame of the window. |
| `test_recording.py` | `test_the_screenshot_says_what_went_wrong` |  |  | The screenshot says what went wrong. |
| `test_renamed.py` | `test_a_game_is_its_code_else_its_size` |  |  | A game is its code else its size. |
| `test_renamed.py` | `test_the_games_in_steam_are_kept_and_the_ones_no_longer_in_steam_forgotten` |  |  | The games in steam are kept and the ones no longer in steam forgotten. |
| `test_renamed.py` | `test_a_game_found_again_takes_the_mark_when_it_is_the_only_match` |  |  | A game found again takes the mark when it is the only match. |
| `test_sensors.py` | `test_values_from_a_bc250` |  |  | Values from a bc250. |
| `test_sensors.py` | `test_cpu_load_over_two_readings` |  |  | Cpu load over two readings. |
| `test_sensors.py` | `test_gpu_load_needs_the_governors_patch` |  |  | Gpu load needs the governors patch. |
| `test_sensors.py` | `test_gpu_load_wrong_table_format` |  |  | Gpu load wrong table format. |
| `test_sensors.py` | `test_network_and_disk_rates` |  |  | Network and disk rates. |
| `test_sensors.py` | `test_counters_that_go_back_give_none` |  |  | Counters that go back give none. |
| `test_sensors.py` | `test_fastest_fan_first_and_unlabelled_fans` |  |  | Fastest fan first and unlabelled fans. |
| `test_sensors.py` | `test_power_average_when_there_is_no_power_input` |  |  | Power average when there is no power input. |
| `test_sensors.py` | `test_governor_errors_give_none` |  |  | Governor errors give none. |
| `test_sensors.py` | `test_missing_sources_give_none` |  |  | Missing sources give none. |
| `test_sensors.py` | `test_garbage_is_ignored` |  |  | Garbage is ignored. |
| `test_sensors.py` | `test_one_network_interface` |  |  | One network interface. |
| `test_sensors.py` | `test_rails_need_the_vrm_module` |  |  | Rails need the vrm module. |
| `test_sensors.py` | `test_rails_from_the_vrm_module` |  |  | Rails from the vrm module. |
| `test_sensors.py` | `test_the_super_io_keeps_the_vrm_temperature_when_the_module_sorts_first` |  |  | The super io keeps the vrm temperature when the module sorts first. |
| `test_sensors.py` | `test_a_rail_channel_that_fails_is_none` |  |  | A rail channel that fails is none. |
| `test_settings.py` | `test_native_file_matches_old_location` |  |  | Native file matches old location. |
| `test_settings.py` | `test_ini_and_org_override` |  |  | Ini and org override. |
| `test_settings.py` | `test_geometry_round_trip` |  |  | Geometry round trip. |
| `test_settings.py` | `test_store_types_and_change_signal` |  |  | Store types and change signal. |
| `test_settings_page.py` | `test_the_boxes_the_values_and_a_change` |  |  | The boxes the values and a change. |
| `test_settings_page.py` | `test_a_value_the_app_does_not_offer_is_shown_as_it_is` |  |  | A value the app does not offer is shown as it is. |
| `test_settings_page.py` | `test_nothing_is_written_while_the_emulator_runs_or_the_file_refuses` |  |  | Nothing is written while the emulator runs or the file refuses. |
| `test_settings_page.py` | `test_the_window_holds_the_page` |  |  | The window holds the page. |
| `test_sound.py` | `test_the_volume_bazzite_remembers` |  |  | A line per stream, the volume and mute as JSON; a space in an application's name is a backslash and an s. |
| `test_sound.py` | `test_the_state_home` |  |  | The state home. |
| `test_sound.py` | `test_the_words` |  |  | The words. |
| `test_sound.py` | `test_unmute_without_a_stream_playing` |  |  | No stream of the emulator plays: a silent one is opened under its name (WirePlumber gives it the remembered mute), unmuted with pactl, and WirePlumber's stored value read back (the way proved on the board, 24-10-2026: 2 s from muted to stored unmuted). |
| `test_sound.py` | `test_unmute_the_stream_that_plays` |  |  | Unmute the stream that plays. |
| `test_sound.py` | `test_unmute_says_what_went_wrong` |  |  | Unmute says what went wrong. |
| `test_steam.py` | `test_the_binary_format_by_hand` |  |  | The binary format by hand. |
| `test_steam.py` | `test_the_entry_and_its_appid` |  |  | The entry and its appid. |
| `test_steam.py` | `test_the_shortcut_icon_is_the_png_beside_a_webp_icon` |  |  | The shortcut icon is the png beside a webp icon. |
| `test_steam.py` | `test_several_shortcuts_in_one_write` |  |  | Several shortcuts in one write. |
| `test_steam.py` | `test_update_keeps_the_play_time_and_remove_takes_the_artwork` |  |  | Update keeps the play time and remove takes the artwork. |
| `test_steam.py` | `test_a_shortcut_of_another_program_taken_out_takes_its_artwork` |  |  | A shortcut made before a game manager's play mode starts the emulator itself, so its number is another's than the change that takes it out (30-10-2026): the artwork under the number it has goes. |
| `test_steam.py` | `test_a_rename_keeps_artwork_whose_number_is_taken_again` |  |  | Two shortcuts that swap names: each number is in use after the change, so no artwork goes. |
| `test_steam.py` | `test_no_users_and_a_damaged_file` |  |  | No users and a damaged file. |
| `test_steam.py` | `test_find_steam` |  |  | Find steam. |
| `test_steam.py` | `test_closed_for_a_change_and_started_again` |  |  | Closed for a change and started again. |
| `test_steam.py` | `test_steam_that_does_not_close_changes_nothing` |  |  | Steam that does not close changes nothing. |
| `test_steam.py` | `test_steam_running_reads_process_names` |  |  | Steam running reads process names. |
| `test_steam.py` | `test_signed_in_reads_the_newest_state_of_the_connection_log` |  |  | Steam's connection log as the owner's board wrote it (22-11-2026), with the account and addresses left out. |
| `test_steam.py` | `test_game_mode` |  |  | Game mode. |
| `test_steam.py` | `test_steam_closes_with_its_own_command` |  |  | Steam closes with its own command. |
| `test_steam.py` | `test_installed_is_steams_program` |  |  | The portal's RT Steam shows only where Steam's program is (owner, 30-10-2026). |
| `test_steam.py` | `test_a_shortcut_is_started_by_its_game_id` |  |  | A game started from its manager goes through Steam (owner, 29-10-2026): steam://rungameid/ with the shortcut's appid in the high half. |
| `test_steam.py` | `test_the_number_of_a_shortcut_as_steams_file_has_it` |  |  | What Start game hands to play_url() (owner, 12-11-2026): the shortcut's appid from Steam's own file, its 32 bits; from its program and name when the file names none; None for a game that has no shortcut. |
| `test_steam.py` | `test_steam_takes_commands_when_its_process_has_the_pipe_open` |  |  | As Steam's own start script tells a running Steam: the process the pid file names has the command pipe open. |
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
| `test_text.py` | `test_fmt_numbered_and_reordered` |  |  | Fmt numbered and reordered. |
| `test_text.py` | `test_fmt_single_pass_and_out_of_range` |  |  | Fmt single pass and out of range. |
| `test_text.py` | `test_fill_only_known_names` |  |  | Fill only known names. |
| `test_text.py` | `test_fill_single_pass` |  |  | Fill single pass. |
| `test_text.py` | `test_plain_tooltip_escapes` |  |  | Plain tooltip escapes. |
| `test_text.py` | `test_window_title` |  |  | Window title. |
| `test_theme.py` | `test_the_default_is_portable` |  |  | The default is portable. |
| `test_theme.py` | `test_a_chosen_theme_is_kept` |  |  | A chosen theme is kept. |
| `test_theme.py` | `test_an_unknown_theme_is_the_default` |  |  | An unknown theme is the default. |
| `test_theme.py` | `test_four_themes` |  |  | Four themes. |
| `test_theme.py` | `test_the_file_on_windows_is_in_the_suites_settings_folder` |  |  | The file on windows is in the suites settings folder. |
| `test_theme.py` | `test_the_file_follows_xdg_config_home` |  |  | The file follows xdg config home. |
| `test_theme.py` | `test_apply_theme` |  |  | Apply theme. |
| `test_theme.py` | `test_surface_style` |  |  | Surface style. |
| `test_theme.py` | `test_muted_lies_between_text_and_window` |  |  | Muted lies between text and window. |
| `test_theme.py` | `test_hover_focus_and_chosen_borders_are_silver` |  |  | Every border under the mouse, with the focus or on the chosen tab is silver (owner, 05-11-2026), a darker silver on the light theme, never the accent; a theme without an outline of its own (the Windows design's amber, Nexus's) keeps its accent. |
| `test_updates.py` | `test_repo_slug` |  |  | Repo slug. |
| `test_updates.py` | `test_version_tuple` |  |  | Version tuple. |
| `test_updates.py` | `test_latest_without_prefix_uses_latest_endpoint` |  |  | Latest without prefix uses latest endpoint. |
| `test_updates.py` | `test_prefix_picks_this_apps_newest_release` |  |  | Prefix picks this apps newest release. |
| `test_updates.py` | `test_prefix_without_match` |  |  | Prefix without match. |
| `test_updates.py` | `test_prefix_follows_pages_until_found` |  |  | Prefix follows pages until found. |
| `test_updates.py` | `test_prefix_stops_at_the_last_page` |  |  | Prefix stops at the last page. |
| `test_updates.py` | `test_prefix_gives_up_after_max_pages` |  |  | Prefix gives up after max pages. |
| `test_updates.py` | `test_errors_never_raise` |  |  | Errors never raise. |
| `test_updates.py` | `test_unexpected_tag` |  |  | Unexpected tag. |
| `test_updates.py` | `test_status` |  |  | Status. |
| `test_updates.py` | `test_checker_runs_job_off_thread` |  |  | Checker runs job off thread. |
| `test_updates.py` | `test_checker_survives_an_error_in_the_job` |  |  | A job that raises: the error goes to sys.excepthook (the app's log), failed(error) is emitted instead of finished, and the checker is free for the next job. |
| `test_updates.py` | `test_failure_text` |  |  | Failure text. |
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
| `test_widgets.py` | `test_tooltip_border_is_the_outline` |  |  | Framed in the theme's outline, silver in the suite's themes, not the accent (owner, 07-11-2026); a theme without an outline of its own (the Windows design's amber, Nexus's) keeps its accent. |
| `test_widgets.py` | `test_tooltip_never_covers_the_cursor` |  |  | Tooltip never covers the cursor. |
| `test_widgets.py` | `test_tooltip_lets_clicks_through` |  |  | Tooltip lets clicks through. |
| `test_widgets.py` | `test_item_view_tooltip_text` |  |  | Item view tooltip text. |
| `test_widgets.py` | `test_tab_tooltip_text` |  |  | A tab's tooltip (setTabToolTip) in the rounded style too (owner, 26-10-2026: the portal's tabs showed Qt's plain one); between the tabs the bar's own, or nothing. |
| `test_widgets.py` | `test_tooltip_filter_is_removed_when_the_app_quits` |  |  | Tooltip filter is removed when the app quits. |
| `test_widgets.py` | `test_tooltip_filter_is_removed_by_uninstall` |  |  | The test sessions' teardown (conftest.py): the app's filter off, so it sees no more events. |
| `test_widgets.py` | `test_manual_tooltip_uses_installed_instance` |  |  | Manual tooltip uses installed instance. |
| `test_widgets.py` | `test_app_header_layout` |  |  | Icon at 96 px spanning the title row (name, version, states, actions) and the second row. |
| `test_widgets.py` | `test_app_header_title_lines_up_with_the_second_row` |  |  | The title's text starts where the second row's does: no padding pushes it to the right. |
| `test_widgets.py` | `test_a_wrapped_labels_minimum_height_follows_its_width` |  |  | A plain wrapped QLabel reports one line as its minimum, whatever it wraps to; a WrappedLabel reports the lines it needs at its width (owner, 24-10-2026: the Settings tab squeezed under a three-line introduction). |
| `test_widgets.py` | `test_an_apps_own_theme` |  |  | An app that is not a suite's (Nexus Releases) draws the widgets with its own theme: the surfaces, the muted text and the accent follow set_theme(), and create_app(theme=) sets it (owner, 26-10-2026: a Nexus app takes Nexus's design). |
| `test_widgets.py` | `test_info_button_opens_its_text_below_it` |  |  | The info symbol (owner, 01-11-2026): a click opens the text in a popup that stays; links work in it. |
| `test_widgets.py` | `test_action_pill_stands_in_for_a_button` |  |  | Action pill stands in for a button. |
| `test_widgets.py` | `test_wheel_guard_leaves_a_value_until_a_click` |  |  | Over a list, a number field or a slider without the focus, the wheel changes nothing and the turn is left ignored, which QApplication::notify then hands to the parent (the page scrolls). |
| `test_wifi.py` | `test_module_tables` |  |  | Module tables. |
| `test_wifi.py` | `test_no_adapter_on_the_board` |  |  | No adapter on the board. |
| `test_wifi.py` | `test_a_stick_on_an_out_of_tree_driver` |  |  | A stick on an out of tree driver. |
| `test_wifi.py` | `test_a_stick_without_a_driver_gets_no_treatment_of_its_own` |  |  | A stick without a driver gets no treatment of its own. |
| `test_wifi.py` | `test_a_realtek_stick_on_the_kernels_driver` |  |  | A realtek stick on the kernels driver. |
| `test_wifi.py` | `test_a_driver_that_is_not_loaded` |  |  | A driver that is not loaded. |
| `test_wifi.py` | `test_missing_firmware_and_no_interface` |  |  | Missing firmware and no interface. |
| `test_wifi.py` | `test_rfkill` |  |  | Rfkill. |
| `test_wifi.py` | `test_a_stick_no_driver_claims` |  |  | A stick no driver claims. |
| `test_wifi.py` | `test_a_stick_in_its_driver_disk_mode` |  |  | A stick in its driver disk mode. |
| `test_wifi.py` | `test_an_intel_pcie_card` |  |  | An intel pcie card. |
| `test_wifi.py` | `test_link_and_band` |  |  | Link and band. |
| `test_wifi.py` | `test_runs_with_the_system_python_in_isolated_mode` |  |  | BC-250 Board Test runs it as root with python3 -I -B and only the standard library: no Qt. |

## dev/dash

53 tests in 6 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_icons.py` | `test_a_suite_with_category_icons_is_told_apart` |  |  | A suite with category icons is told apart. |
| `test_icons.py` | `test_whole_set_runs_first_then_each_size_in_order` |  |  | Whole set runs first then each size in order. |
| `test_icons.py` | `test_icon_names_match_the_nexus_tool` |  |  | Icon names match the nexus tool. |
| `test_icons.py` | `test_dialog_runs_the_conversions_and_shows_their_output` |  |  | Dialog runs the conversions and shows their output. |
| `test_icons.py` | `test_dialog_stops_at_the_first_failure` |  |  | Dialog stops at the first failure. |
| `test_icons.py` | `test_dialog_on_a_suite_without_category_icons_is_greyed_out` |  |  | Dialog on a suite without category icons is greyed out. |
| `test_icons.py` | `test_dialog_converts_real_images_in_a_copy_of_the_icons` |  |  | The whole way, with the suite's own tool on a copy of its icons and the apps' copies. |
| `test_issues.py` | `test_open_issues_without_pull_requests` |  |  | GitHub's issues list holds the pull requests too: Close issues shows the issues only. |
| `test_issues.py` | `test_close_commands` |  |  | Close commands. |
| `test_issues.py` | `test_the_dialog_lists_the_open_ones_and_ticks` |  |  | The dialog lists the open ones and ticks. |
| `test_issues.py` | `test_the_tile_opens_the_dialog_and_closes_the_ticked` |  |  | The tile opens the dialog and closes the ticked. |
| `test_issues.py` | `test_close_issues_runs_gh_for_each_in_turn` |  |  | Close issues runs gh for each in turn. |
| `test_issues.py` | `test_close_issues_without_gh_closes_nothing` |  |  | Close issues without gh closes nothing. |
| `test_issues.py` | `test_a_gh_that_does_not_start_is_said` |  |  | A gh that does not start is said. |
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
| `test_main_window.py` | `test_on_windows_an_app_without_run_ps1_and_the_tours_are_off` |  |  | On Windows an app starts with its run.ps1: one without it is off and says so. |
| `test_main_window.py` | `test_a_click_on_an_app_starts_it_and_says_so` |  |  | A click on an app starts it and says so. |
| `test_main_window.py` | `test_a_click_on_a_tool_opens_its_dialog_on_the_suite` |  |  | A click on a tool opens its dialog on the suite. |
| `test_main_window.py` | `test_a_checkout_without_tools_or_apps` |  |  | A checkout without tools or apps. |
| `test_main_window.py` | `test_start_runs_the_apps_script_in_its_folder_with_a_log` |  |  | Start runs the apps script in its folder with a log. |
| `test_main_window.py` | `test_start_runs_the_apps_powershell_script_on_windows` |  |  | The script really runs: PowerShell started without a console (DETACHED_PROCESS) quit at once with code 0. |
| `test_main_window.py` | `test_the_logs_are_in_the_suites_folder_on_windows` |  |  | %LOCALAPPDATA%\bc250-windows-suite\nexus-dashboard-windows on Windows (workspace rule 52), the cache folder elsewhere. |
| `test_main_window.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |
| `test_main_window.py` | `test_a_click_on_the_header_icon_opens_the_suites_wiki` |  |  | A click on the header icon opens the suites wiki. |
| `test_replace.py` | `test_nobody_open` |  |  | Nobody open. |
| `test_replace.py` | `test_the_open_window_closes_when_asked_and_only_then` |  |  | The open window closes when asked and only then. |
| `test_replace.py` | `test_a_dashboard_that_does_not_answer_is_ended` |  |  | A dashboard that does not answer is ended. |
| `test_tours.py` | `test_every_program_of_the_manifest_once_in_its_order` |  |  | Every program of the manifest once in its order. |
| `test_tours.py` | `test_the_commands_carry_the_options` |  |  | The commands carry the options. |
| `test_tours.py` | `test_a_size_other_than_1080p_is_passed_on_and_names_the_video` |  |  | --size goes to the scripts only for 1440p and 2160p, so an older checkout's scripts still run at 1080p; the video is then named as the scripts name it, -2160p before .mp4. |
| `test_tours.py` | `test_the_dialogs_record_at_the_chosen_size` |  |  | The dialogs record at the chosen size. |
| `test_tours.py` | `test_the_apps_dialog_records_the_ticked_apps_one_after_another` |  |  | The apps dialog records the ticked apps one after another. |
| `test_tours.py` | `test_a_failed_run_is_named_and_the_next_one_still_runs` |  |  | A failed run is named and the next one still runs. |
| `test_tours.py` | `test_stop_ends_the_recording_and_what_it_started` |  |  | Stop ends the recording and what it started. |
| `test_tours.py` | `test_the_portal_dialog_records_into_videos_with_the_wiki_copy_when_asked` |  |  | The portal dialog records into videos with the wiki copy when asked. |
| `test_tours.py` | `test_a_checkout_without_the_tour_scripts_gets_the_dialog_greyed_out` |  |  | Without record-tour.sh the dialog says so and records nothing. |

## dev/deps

107 tests in 6 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_bazzite.py` | `test_the_owners_board_up_to_date` |  |  | The running image first, the previous one kept for a rollback: nothing waits. |
| `test_bazzite.py` | `test_an_update_waits_for_a_restart` |  |  | An update waits for a restart. |
| `test_bazzite.py` | `test_a_rollback_is_not_an_update` |  |  | A rollback is not an update. |
| `test_bazzite.py` | `test_the_updater_failed_or_stopped_running` |  |  | The updater failed or stopped running. |
| `test_bazzite.py` | `test_not_bazzite_or_rpm_ostree_failing` |  |  | Not bazzite or rpm ostree failing. |
| `test_bazzite.py` | `test_only_reads` |  |  | rpm-ostree status and systemctl show: nothing that changes the system. |
| `test_bazzite.py` | `test_a_flattened_image_reads_os_release_and_never_runs_rpm_ostree` |  |  | A PS5 image (19-11-2026): no /run/ostree-booted, rpm-ostree refuses; the version is os-release's. |
| `test_bazzite.py` | `test_os_release_versions` |  |  | Os release versions. |
| `test_dependencies.py` | `test_catalog_lists_python_and_external_dependencies` |  |  | Catalog lists python and external dependencies. |
| `test_dependencies.py` | `test_app_has_the_standard_layout` |  |  | A Nexus app in dev/deps, its catalog per suite (owner, 07-11-2026: the suite's Dependency Checker moved here). |
| `test_dependencies.py` | `test_catalog_matches_all_runtime_requirement_manifests` |  |  | Catalog matches all runtime requirement manifests. |
| `test_dependencies.py` | `test_catalog_apps_match_the_portal_manifest` |  |  | Names and launchers come from portal/apps.toml (name, detect), so an installed app is found. |
| `test_dependencies.py` | `test_every_tool_names_its_need_and_root` |  |  | Every tool names its need and root. |
| `test_dependencies.py` | `test_external_tool_catalog_covers_app_specific_tools` |  |  | External tool catalog covers app specific tools. |
| `test_dependencies.py` | `test_catalog_tools_are_used_by_the_apps_that_list_them` |  |  | Each tool is named in the code of each owner: an app's folder, or core's or the portal's at the root. |
| `test_dependencies.py` | `test_unknown_owner_and_need_are_catalog_errors` |  |  | Unknown owner and need are catalog errors. |
| `test_dependencies.py` | `test_launcher_python_reads_the_exec_line` |  |  | Launcher python reads the exec line. |
| `test_dependencies.py` | `test_installed_environments_follow_each_launcher` |  |  | Installed environments follow each launcher. |
| `test_dependencies.py` | `test_core_is_installed_with_any_app` |  |  | core has no launcher: the tools it runs are needed while any app is installed, and not without one. |
| `test_dependencies.py` | `test_environment_versions_read_site_packages` |  |  | Environment versions read site packages. |
| `test_dependencies.py` | `test_environment_versions_read_lib64_too` |  |  | Fedora's Python 3.15 keeps lib64/ apart from lib/: a compiled package (PyQt6) is in lib64/, pip in lib/. |
| `test_dependencies.py` | `test_packages_are_checked_in_each_app_environment` |  |  | A package of an app with its own venv is found there, not reported missing from the shared one. |
| `test_dependencies.py` | `test_packages_of_apps_that_are_not_installed_are_not_needed` |  |  | Packages of apps that are not installed are not needed. |
| `test_dependencies.py` | `test_package_version_that_misses_the_requirement_is_reported` |  |  | Package version that misses the requirement is reported. |
| `test_dependencies.py` | `test_package_checks_preserve_independent_results` |  |  | Package checks preserve independent results. |
| `test_dependencies.py` | `test_satisfies` |  |  | Satisfies. |
| `test_dependencies.py` | `test_tool_check_reports_path` |  |  | Tool check reports path. |
| `test_dependencies.py` | `test_tools_are_found_in_the_apps_extra_folders` |  |  | A launch from the menu may lack ~/.local/bin on PATH; the apps look there anyway. |
| `test_dependencies.py` | `test_mprime_is_found_where_its_download_is_unpacked` |  |  | mprime is a tarball from mersenne.org, unpacked into ~/mprime and on no PATH: found at the catalog's locations. |
| `test_dependencies.py` | `test_either_speed_test_will_do` |  |  | Either speed test will do. |
| `test_dependencies.py` | `test_flashrom_check_requires_internal_programmer` |  |  | Flashrom check requires internal programmer. |
| `test_dependencies.py` | `test_latest_pypi_version_uses_project_json` |  |  | Latest pypi version uses project json. |
| `test_dependencies.py` | `test_bad_pypi_response_is_an_explicit_check_error` |  |  | Bad pypi response is an explicit check error. |
| `test_dependencies.py` | `test_known_vulnerabilities_merge_aliases_and_link_the_cve` |  |  | OSV.dev has a GHSA and a PYSEC entry for one CVE: shown once, under the CVE ID, linked to Snyk. |
| `test_dependencies.py` | `test_no_known_vulnerabilities` |  |  | No known vulnerabilities. |
| `test_dependencies.py` | `test_vulnerabilities_are_checked_once_per_installed_version` |  |  | Vulnerabilities are checked once per installed version. |
| `test_dependencies.py` | `test_a_failed_vulnerability_check_is_not_reported_as_clean` |  |  | A failed vulnerability check is not reported as clean. |
| `test_dependencies.py` | `test_ffmpeg_is_asked_of_console_links_native_core` |  |  | Ffmpeg is asked of console links native core. |
| `test_dependencies.py` | `test_ffmpeg_not_found_without_the_app_or_its_core` |  |  | Ffmpeg not found without the app or its core. |
| `test_dependencies.py` | `test_console_link_lists_what_the_stream_needs` |  |  | Console link lists what the stream needs. |
| `test_dependencies.py` | `test_too_old_only_when_a_newer_version_would_do` |  |  | Too old only when a newer version would do. |
| `test_dependencies.py` | `test_environment_needs_update` |  |  | Environment needs update. |
| `test_fixes.py` | `test_nothing_broken_needs_no_fix` |  |  | Nothing broken needs no fix. |
| `test_fixes.py` | `test_missing_and_outdated_packages_go_into_their_own_venv` |  |  | Missing and outdated packages go into their own venv. |
| `test_fixes.py` | `test_a_fix_the_app_does_not_accept_is_not_for_fix` |  |  | A vulnerability fixed only in a release above the app's specifier: pip cannot meet both (owner, 20-11-2026: "paramiko>=3.4,<5,>=5.0.0", no version found), so Fix leaves it and the card says the app comes first. |
| `test_fixes.py` | `test_a_missing_required_tool_comes_from_homebrew_first_then_rpm_ostree` |  |  | A missing required tool comes from homebrew first then rpm ostree. |
| `test_fixes.py` | `test_optional_and_unfixable_tools_stay_out` |  |  | Optional and unfixable tools stay out. |
| `test_fixes.py` | `test_every_tool_names_at_most_one_formula_and_package` |  |  | Every tool names at most one formula and package. |
| `test_fixes.py` | `test_the_reminder_says_what_needs_the_user` |  |  | The reminder says what needs the user. |
| `test_fixes.py` | `test_the_notification_waits_for_a_button` |  |  | The notification waits for a button. |
| `test_fixes.py` | `test_remind_opens_the_app_on_a_click` |  |  | Remind opens the app on a click. |
| `test_fixes.py` | `test_an_empty_plan_is_false` |  |  | An empty plan is false. |
| `test_fixes.py` | `test_the_machines_updates_alone_make_a_notification_with_fix` |  |  | The hourly timer's sources are Nexus Dependencies' since 09-11-2026: Homebrew's updates alone are worth a word. |
| `test_fixes.py` | `test_a_flattened_image_installs_with_dnf_and_a_checkbox_per_package` |  |  | No ostree (a PS5 image): the Fedora package with dnf through pkexec, there at once, no rpm-ostree. |
| `test_fixes.py` | `test_chosen_keeps_the_checked_packages_and_a_kernel_restarts` |  |  | Chosen keeps the checked packages and a kernel restarts. |
| `test_system.py` | `test_every_source_with_its_updates_and_its_step` |  |  | Every source with its updates and its step. |
| `test_system.py` | `test_everything_current` |  |  | Everything current. |
| `test_system.py` | `test_a_venv_left_on_an_older_python_says_so` |  |  | Bazzite's image moved python3 to 3.15: the venv's python follows it, without the packages it had for 3.14. |
| `test_system.py` | `test_sources_this_machine_lacks_are_left_out` |  |  | Sources this machine lacks are left out. |
| `test_system.py` | `test_a_source_that_fails_says_why_and_offers_nothing` |  |  | A source that fails says why and offers nothing. |
| `test_system.py` | `test_homebrew_off_the_path_is_still_found` |  |  | A timer's service has no Homebrew on its PATH: Bazzite's own place is looked at. |
| `test_system.py` | `test_the_parsers_keep_to_what_the_tools_print` |  |  | The parsers keep to what the tools print. |
| `test_system.py` | `test_a_new_fedora_release_is_not_installed_by_a_click` |  |  | 44 → 45 changed the system's Python under the venv on 09-11-2026: such an image has the steps, not a step. |
| `test_system.py` | `test_major_versions_are_named` |  |  | Major versions are named. |
| `test_system.py` | `test_every_source_says_what_update_does` |  |  | Every source says what update does. |
| `test_system.py` | `test_dnf_lists_the_updates_with_the_kernel_and_its_restart` |  |  | Dnf lists the updates with the kernel and its restart. |
| `test_system.py` | `test_dnf_with_nothing_newer_or_failing` |  |  | Dnf with nothing newer or failing. |
| `test_system.py` | `test_a_flattened_image_has_dnf_instead_of_the_image` |  |  | A flattened image has dnf instead of the image. |
| `test_system.py` | `test_mprime_is_checked_against_mersenne_orgs_page_and_updated_by_board_tests_installer` |  |  | Prime95's mprime, when Quickfix installed it: the release in ~/mprime/.release against the one the download page lists; Update runs Board Test's installer, which installs that release (owner, 20-11-2026). |
| `test_system.py` | `test_xdm_is_checked_against_githubs_latest_release_and_updated_from_its_archive` |  |  | Xtreme Download Manager, unpacked into ~/.local/opt/xdm-app: the version its launcher was built as against GitHub's latest release; Update takes the release's Linux x64 archive with the SHA-256 GitHub lists. |
| `test_system.py` | `test_xdms_update_puts_the_checked_archive_in_the_folders_place` |  |  | xdm_update.sh, run as Update runs it: the archive is checked against its SHA-256 and replaces the folder; a wrong SHA-256 changes nothing. |
| `test_upstreams.py` | `test_the_catalog_is_in_sync_with_the_apps` |  |  | The apps' names and launchers are the portal's: dev/deps/run.sh --sync-upstreams fixes this. |
| `test_upstreams.py` | `test_every_emulator_app_is_listed` |  |  | Every app with an emulator.py has its card, with its pins read from that file (owner, 28-11-2026). |
| `test_upstreams.py` | `test_a_new_pin_makes_the_catalog_stale` |  |  | A new pin makes the catalog stale. |
| `test_upstreams.py` | `test_newer_by_version_build_and_date` |  |  | Newer by version build and date. |
| `test_upstreams.py` | `test_an_emulator_card_compares_the_pin_with_github` |  |  | An emulator card compares the pin with github. |
| `test_upstreams.py` | `test_the_reminder_names_a_newer_build_once` |  |  | The reminder names a newer build once. |
| `test_upstreams.py` | `test_a_renamed_app_makes_the_catalog_stale` |  |  | A renamed app makes the catalog stale. |
| `test_upstreams.py` | `test_sonys_firmware_is_news_once` |  |  | The first look learns the versions; a later one names what changed; the one after says nothing again. |
| `test_upstreams.py` | `test_the_ps4_list_is_read_by_its_one_attribute` |  |  | The ps4 list is read by its one attribute. |
| `test_upstreams.py` | `test_the_system_software_pages_give_their_newest_version` |  |  | The PS5's and the Portal's pages: the first version a person reads, not the site's own numbers. |
| `test_upstreams.py` | `test_every_card_links_to_sonys_pages` |  |  | Every card links to sonys pages. |
| `test_upstreams.py` | `test_every_emulator_card_links_to_its_project_on_github` |  |  | Owner, 28-11-2026: the GitHub link on each emulator's card, also when GitHub could not be asked. |
| `test_window.py` | `test_window_displays_package_and_tool_results` |  |  | Window displays package and tool results. |
| `test_window.py` | `test_missing_package_in_an_app_environment_is_reported` |  |  | Missing package in an app environment is reported. |
| `test_window.py` | `test_tools_that_need_root_say_so` |  |  | Tools that need root say so. |
| `test_window.py` | `test_about_popup_describes_the_purpose` |  |  | About popup describes the purpose. |
| `test_window.py` | `test_cve_marks` |  |  | Cve marks. |
| `test_window.py` | `test_missing_tools_advise_what_they_are_needed_for` |  |  | Missing tools advise what they are needed for. |
| `test_window.py` | `test_needs_update_when_an_app_wants_newer_or_a_release_fixes_a_vulnerability` |  |  | Needs update when an app wants newer or a release fixes a vulnerability. |
| `test_window.py` | `test_the_bazzite_card_on_top` |  |  | An update waiting for a restart: the card says so first, in the system section above the packages. |
| `test_window.py` | `test_the_bazzite_card_without_bazzite` |  |  | The bazzite card without bazzite. |
| `test_window.py` | `test_fix_is_off_until_there_is_something_to_fix` |  |  | Fix is off until there is something to fix. |
| `test_window.py` | `test_fix_asks_with_every_command_and_no_changes_nothing` |  |  | Fix asks with every command and no changes nothing. |
| `test_window.py` | `test_fix_offered_at_once_with_fix` |  |  | --fix: the notification's Fix… button asks as soon as the check is done, once. |
| `test_window.py` | `test_the_question_names_a_restart_and_what_fix_leaves` |  |  | The question names a restart and what fix leaves. |
| `test_window.py` | `test_the_fix_dialog_runs_the_steps_and_stops_at_a_failure` |  |  | The fix dialog runs the steps and stops at a failure. |
| `test_window.py` | `test_the_machines_updates_have_a_card_each` |  |  | Every update system wide is shown (09-11-2026: the hourly notice named updates the window did not). |
| `test_window.py` | `test_a_cards_update_asks_for_its_own_step_alone` |  |  | A cards update asks for its own step alone. |
| `test_window.py` | `test_fix_offered_for_the_machines_updates_alone` |  |  | --fix from a notification about Homebrew alone: the question comes once both checks are done. |
| `test_window.py` | `test_an_image_of_a_new_fedora_release_is_by_hand` |  |  | A system-wide change has no Update: the card says why, and its i gives the steps. |
| `test_window.py` | `test_the_firmware_has_a_section_of_its_own` |  |  | The firmware has a section of its own. |
| `test_window.py` | `test_the_emulators_have_a_section_of_their_own` |  |  | The emulators have a section of their own. |
| `test_window.py` | `test_a_cards_links_are_on_the_card_and_open_in_the_browser` |  |  | Owner, 28-11-2026: every link clickable, Sony's pages and GitHub on the card itself. |
| `test_window.py` | `test_the_question_has_a_checkbox_per_package` |  |  | Only what stays checked is updated (owner, 19-11-2026: "no checkmark, no update/install"). |
| `test_window.py` | `test_the_question_for_dnf_names_pkexec_and_the_kernels_restart` |  |  | The question for dnf names pkexec and the kernels restart. |
| `test_window.py` | `test_a_dnf_card_updates_the_checked_packages_alone` |  |  | A dnf card updates the checked packages alone. |

## dev/flight

21 tests in 3 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_main_window.py` | `test_a_running_recorder` |  |  | A running recorder. |
| `test_main_window.py` | `test_the_minutes_around_a_typed_time` |  |  | The minutes around a typed time. |
| `test_main_window.py` | `test_install_asks_first` |  |  | Install asks first. |
| `test_main_window.py` | `test_stop_start_and_at_boot` |  |  | Stop start and at boot. |
| `test_main_window.py` | `test_a_failed_action_says_why_and_a_canceled_password_is_no_error` |  |  | A failed action says why and a canceled password is no error. |
| `test_main_window.py` | `test_an_older_installed_recorder_is_replaced_at_start` |  |  | An older installed recorder is replaced at start. |
| `test_main_window.py` | `test_the_service_state_and_its_commands` |  |  | The service state and its commands. |
| `test_reader.py` | `test_the_days_newest_first` |  |  | The days newest first. |
| `test_reader.py` | `test_times` |  |  | Times. |
| `test_reader.py` | `test_the_minutes_around_a_time` |  |  | The minutes around a time. |
| `test_reader.py` | `test_without_a_time_the_last_ten_minutes` |  |  | Without a time the last ten minutes. |
| `test_reader.py` | `test_no_lines` |  |  | No lines. |
| `test_reader.py` | `test_sizes` |  |  | Sizes. |
| `test_recorder.py` | `test_a_line_has_every_column` |  |  | A line has every column. |
| `test_recorder.py` | `test_memory_readings_without_their_files` |  |  | Memory readings without their files. |
| `test_recorder.py` | `test_the_busiest_program_is_the_one_that_used_most_cpu_since_the_last_look` |  |  | The busiest program is the one that used most cpu since the last look. |
| `test_recorder.py` | `test_a_new_day_gets_its_heading_and_the_oldest_days_go` |  |  | A new day gets its heading and the oldest days go. |
| `test_recorder.py` | `test_the_helper_installs_switches_and_removes` |  |  | The helper installs switches and removes. |
| `test_recorder.py` | `test_the_helpers_simple_actions` |  |  | The helpers simple actions. |
| `test_recorder.py` | `test_the_helper_says_why_it_failed` |  |  | The helper says why it failed. |
| `test_recorder.py` | `test_the_recorder_and_the_helper_need_only_the_standard_library` |  |  | The recorder and the helper need only the standard library. |

## dev/garbage

9 tests in 1 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_garbage.py` | `test_it_finds_the_full_places_largest_first` |  |  | It finds the full places largest first. |
| `test_garbage.py` | `test_the_trash_shows_with_any_file_in_it` |  |  | The Trash shows whatever it holds, a file of a few KB too (owner, 24-11-2026); an empty one does not. |
| `test_garbage.py` | `test_emptying_the_trash_leaves_nothing_to_show` |  |  | The desktop keeps directorysizes beside files and info, its list of the trashed folders' sizes. |
| `test_garbage.py` | `test_the_crash_dumps_take_root` |  |  | The crash dumps take root. |
| `test_garbage.py` | `test_homebrew_only_where_it_is_installed` |  |  | Homebrew only where it is installed. |
| `test_garbage.py` | `test_homebrews_own_cache_is_not_garbage` |  |  | Homebrews own cache is not garbage. |
| `test_garbage.py` | `test_it_tells_from_a_gigabyte_once_a_day` |  |  | It tells from a gigabyte once a day. |
| `test_garbage.py` | `test_the_users_places_go_alone_and_the_systems_with_one_password` |  |  | The users places go alone and the systems with one password. |
| `test_garbage.py` | `test_the_window_lists_the_places_checked` |  |  | The window lists the places checked. |

## dev/itests

15 tests in 1 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_runner.py` | `test_discovery_excludes_the_helpers_and_takes_the_bash_scripts` |  |  | Discovery excludes the helpers and takes the bash scripts. |
| `test_runner.py` | `test_a_script_runs_with_bash` |  |  | A script runs with bash. |
| `test_runner.py` | `test_the_suites_tests_are_in_its_tools` |  |  | The suites tests are in its tools. |
| `test_runner.py` | `test_runner_adds_homebrew_fakeroot_directory_to_path` |  |  | Runner adds homebrew fakeroot directory to path. |
| `test_runner.py` | `test_runner_process_can_find_fakeroot_from_homebrew` |  |  | Runner process can find fakeroot from homebrew. |
| `test_runner.py` | `test_runner_executes_selected_tests_in_order_and_continues_after_failure` |  |  | Runner executes selected tests in order and continues after failure. |
| `test_runner.py` | `test_runner_rejects_helpers_and_scripts_outside_the_tests_folder` |  |  | Runner rejects helpers and scripts outside the tests folder. |
| `test_runner.py` | `test_window_lists_the_suites_tests` |  |  | Window lists the suites tests. |
| `test_runner.py` | `test_window_on_the_real_checkout_lists_the_suites_installer_tests` |  |  | Window on the real checkout lists the suites installer tests. |
| `test_runner.py` | `test_a_checkout_without_tests_says_so` |  |  | A checkout without tests says so. |
| `test_runner.py` | `test_window_shows_green_check_and_red_cross_at_row_end` |  |  | Window shows green check and red cross at row end. |
| `test_runner.py` | `test_window_keeps_previous_results_when_another_test_starts` |  |  | Window keeps previous results when another test starts. |
| `test_runner.py` | `test_cancel_stops_the_current_test_and_skips_queued_tests` |  |  | Cancel stops the current test and skips queued tests. |
| `test_runner.py` | `test_installer_creates_desktop_entries_and_uninstalls_only_them` |  |  | Installer creates desktop entries and uninstalls only them. |
| `test_runner.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |

## dev/marketing

31 tests in 2 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_article.py` | `test_copy_has_a_line_for_every_app_and_category` |  |  | A new app in the portal fails here until copy.md has its line (owner, 25-11-2026: kept in sync). |
| `test_article.py` | `test_missing_names_an_app_without_a_line_and_a_line_for_nothing` |  |  | Missing names an app without a line and a line for nothing. |
| `test_article.py` | `test_every_part_of_the_copy_is_there` |  |  | Every part of the copy is there. |
| `test_article.py` | `test_the_page_shows_every_portal_app_and_no_development_app` |  |  | The page shows every portal app and no development app. |
| `test_article.py` | `test_the_count_comes_from_the_portal` |  |  | The count comes from the portal. |
| `test_article.py` | `test_the_page_links_the_release_the_wiki_the_video_and_github` |  |  | The page links the release the wiki the video and github. |
| `test_article.py` | `test_the_license_and_the_disclaimer_are_the_readmes` |  |  | The license and the disclaimer are the readmes. |
| `test_article.py` | `test_a_readme_link_points_at_the_repository` |  |  | A readme link points at the repository. |
| `test_article.py` | `test_the_changes_board_mark_follows_apps_toml` |  |  | The changes board mark follows apps toml. |
| `test_article.py` | `test_stills_and_hero_go_along_when_there_are_some` |  |  | Stills and hero go along when there are some. |
| `test_article.py` | `test_write_puts_every_file_beside_the_page` |  |  | Write puts every file beside the page. |
| `test_article.py` | `test_every_file_of_the_page_exists` |  |  | Every file of the page exists. |
| `test_article.py` | `test_the_preview_is_one_file_with_nothing_beside_it` |  |  | A browser in a sandbox (a Flatpak) gets only the file it opens: the preview refers to no file beside it. |
| `test_article.py` | `test_the_quickfix_card_has_only_its_line_from_the_copy` |  |  | The quickfix card is like every other card: its one line from copy.md, no list of names under it (owner, 26-11-2026). |
| `test_article.py` | `test_and_more_sits_above_the_safety_band` |  |  | And more sits above the safety band. |
| `test_article.py` | `test_changes_and_publish_touch_only_the_articles_files` |  |  | Changes and publish touch only the articles files. |
| `test_article.py` | `test_publish_commands_commit_the_articles_files_and_push` |  |  | Run against a local bare repository: the commit has the article's files, its message, and reaches the remote. |
| `test_article.py` | `test_unsent_lists_what_github_lacks_until_the_push` |  |  | An Export into the website's folder writes the article without a commit (owner, 30-11-2026: the app said Up to date). |
| `test_article.py` | `test_unsent_is_empty_without_git` |  |  | Unsent is empty without git. |
| `test_article.py` | `test_each_headline_line_in_the_copy_is_a_line_on_the_page` |  |  | copy.md sets where the headline breaks: a line there is a line on the page (owner, 25-11-2026). |
| `test_article.py` | `test_the_specs_row_has_its_numbers_and_their_notes` |  |  | The board's numbers sit under the hero, a label with asterisks has its note at the bottom (owner, 26-11-2026), and a copy.md without the "Specs" part has no row. |
| `test_main_window.py` | `test_a_row_for_every_app` |  |  | A row for every app. |
| `test_main_window.py` | `test_current_stills_cannot_be_taken_again` |  |  | Current stills cannot be taken again. |
| `test_main_window.py` | `test_export_never_takes_a_folder_that_is_there` |  |  | Export never takes a folder that is there. |
| `test_main_window.py` | `test_export_writes_into_a_git_checkout_itself` |  |  | A git checkout, as the website's (owner, 26-11-2026): the article goes straight in, no dated folder. |
| `test_main_window.py` | `test_publish_says_when_the_website_is_behind` |  |  | Publish says when the website is behind. |
| `test_main_window.py` | `test_website_url_from_the_remote_or_the_cname` |  |  | Website url from the remote or the cname. |
| `test_main_window.py` | `test_the_globe_is_on_with_a_website` |  |  | The globe is on with a website. |
| `test_main_window.py` | `test_only_this_suites_website_and_its_own_settings` |  |  | The twin publishes only to its own suite's website, and keeps its folders under its own name in the settings file both twins share (owner, 26-11-2026: the PS5 article was pushed to the BC-250 website). |
| `test_main_window.py` | `test_each_suite_has_its_own_preview_file` |  |  | Both suites' twins have the same app ID, so the preview is named after the suite (owner, 25-11-2026). |
| `test_main_window.py` | `test_the_pencil_opens_copy_md` |  |  | The pencil beside the line that names copy.md opens the file in the default editor (owner, 26-11-2026). |

## dev/nrt

136 tests in 4 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_command_line.py` | `test_plain_drops_colours_and_progress_returns` |  |  | Plain drops colours and progress returns. |
| `test_command_line.py` | `test_the_commands_a_step_shows` |  |  | Retract's block: its commands without the comments; a # inside quotes is part of the command. |
| `test_command_line.py` | `test_commands_offered_go_on_the_line_not_run` |  |  | Commands offered go on the line not run. |
| `test_command_line.py` | `test_the_board_checks_go_to_a_terminal` |  |  | check-release.sh asks for the sudo password and keeps the portal running, which the line cannot do (owner, 03-11-2026: run here, sudo asked through KDE's dialog at every one of the installer's 14 calls). |
| `test_command_line.py` | `test_without_bash_it_says_so` |  |  | Without bash it says so. |
| `test_command_line.py` | `test_runs_in_the_checkout_and_streams_the_output` |  |  | Runs in the checkout and streams the output. |
| `test_command_line.py` | `test_cd_carries_over_and_a_failure_shows_its_code` |  |  | Cd carries over and a failure shows its code. |
| `test_command_line.py` | `test_nothing_waits_for_input` |  |  | Input is closed and git asks nothing: a read ends at once, git commit without -m names the way out. |
| `test_command_line.py` | `test_stop_interrupts_the_command_and_what_it_started` |  |  | Ctrl+C ends the command; a job it started in the background (which ignores Ctrl+C in a script) ends too. |
| `test_command_line.py` | `test_clear_empties_the_output` |  |  | Clear empties the output. |
| `test_command_line.py` | `test_history_with_up_and_down_kept_in_the_settings` |  |  | History with up and down kept in the settings. |
| `test_command_line.py` | `test_run_now_runs_a_button_command` |  |  | The window's git buttons: their command runs as if typed (in the history too), not while another runs; how it ended is kept, so a commit's message goes only when it passed. |
| `test_command_line.py` | `test_every_command_and_its_output_are_logged` |  |  | Every command and its output are logged. |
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
| `test_flow.py` | `test_a_portal_version_raised_after_a_published_release_is_the_next_release` |  |  | The portal's version raised in a commit after its release was published (owner, 07-11-2026: NRT showed the release on GitHub done and offered the device test of bc250-portal-v10.1.0, a draft no run had built): the run's own portal is out, so that release is over and Start new release is next; the draft is read at the run's commit. |
| `test_flow.py` | `test_a_push_git_has_not_fetched_lights_the_pull` |  |  | The release's Pin ... |
| `test_flow.py` | `test_the_device_test_and_publish` |  |  | The device test and publish. |
| `test_flow.py` | `test_the_portal_choice_holds_only_the_drafts` |  |  | A tag published since the choice was filled leaves it (owner, 05-11-2026: the choice stayed on portal-v15.2.0, so Publish published it again): only the draft is left. |
| `test_flow.py` | `test_not_ok_is_the_runs_and_a_fix_goes_on_from_commit` |  |  | Not ok is the runs and a fix goes on from commit. |
| `test_flow.py` | `test_commit_offers_the_portal_bump_when_apps_toml_changed` |  |  | apps.toml changed since the last portal release (an app added): the commit's manifest check would refuse the commit, so Commit offers the portal bump (owner, 02-11-2026) and writes it with its CHANGELOG entry on a yes; on a no nothing is committed and the output says why. |
| `test_flow.py` | `test_a_commit_that_fails_says_so_and_nrt_keeps_running` |  |  | An error in Commit (30-11-2026: an apps.toml that did not read ended NRT on SIGABRT) commits nothing, and the Commands tab says the commit failed. |
| `test_flow.py` | `test_the_step_being_done_says_a_command_runs` |  |  | While its command runs (owner, 05-11-2026: Push stayed lit for its two minutes of CI's jobs, which read as "push again"), the step to do has a teal ⋯ and says what runs, and its pill rests. |
| `test_flow.py` | `test_ci_here_is_read_from_its_output` |  |  | The Push step's tools/ci-local.sh (owner, 15-11-2026: the push seemed to hang, a failed job went unseen). |
| `test_flow.py` | `test_a_run_asked_to_run_again_is_not_asked_twice` |  |  | A run asked to run again is not asked twice. |
| `test_flow.py` | `test_why_a_push_ended_badly` |  |  | Why a push ended badly. |
| `test_flow.py` | `test_the_push_shows_ci_here_and_a_failure_stays_on_its_step` |  |  | The push shows ci here and a failure stays on its step. |
| `test_flow.py` | `test_a_push_github_has_no_runs_of_yet_shows_no_old_failure` |  |  | Right after a push, GitHub's newest runs are the commit's before: one that failed showed this push as failed until GitHub had started its runs (owner, 15-11-2026). |
| `test_flow.py` | `test_the_portal_video_check` |  |  | tools/portal_tour.py --check: "" when the video is current or the suite has none, else why it waits. |
| `test_flow.py` | `test_githubs_time_of_a_release_is_its_ci_before_start_and_from_its_commit_to_the_end_of_its_run` |  |  | Two releases in the checkout, each a commit on top of the one CI passed on; a failed run and a run on a tag are no releases; what the owner waited between CI and Start is not counted. |
| `test_flow.py` | `test_a_release_that_still_runs_counts_the_time_so_far_and_a_first_release_has_no_deviation` |  |  | A release that still runs counts the time so far and a first release has no deviation. |
| `test_flow.py` | `test_times_and_deviations_in_words` |  |  | Times and deviations in words. |
| `test_flow.py` | `test_the_clock_starts_with_the_first_step_pressed_and_ends_when_the_release_on_github_passed` |  |  | Owner, 20-11-2026: the current release is "the release that is NOW started with step 1 in NRT". |
| `test_flow.py` | `test_the_clock_counts_the_work_and_not_the_waiting` |  |  | Owner, 20-11-2026 ("very bizarre numbers"): a window left open between Get up to date and Commit counted 40 minutes of waiting, 48 minutes against the 3 of the release before. |
| `test_flow.py` | `test_the_page_shows_the_previous_release_the_current_one_and_the_deviation` |  |  | Owner, 20-11-2026: opened for a new release, what is out is the Previous release, with GitHub's own time (its CI and its release run) while this tool did not time it; the Current release is a dash until its first step is pressed, then counts; the deviation and its banner are the current one against the previous. |
| `test_flow.py` | `test_a_clock_left_running_is_kept_and_one_that_ended_or_is_old_is_not` |  |  | A clock left running is kept and one that ended or is old is not. |
| `test_flow.py` | `test_the_times_are_read_through_the_windows_source` |  |  | The build indicator asks with each look (check_times): the source runs off the GUI thread and its answer fills the boxes; a source that cannot reach GitHub leaves them as they were. |
| `test_flow.py` | `test_the_time_boxes_are_wide` |  |  | Owner, 20-11-2026: wider; "9 min 39 s so far" filled its box. |
| `test_flow.py` | `test_start_follows_by_itself_when_this_window_saw_ci_pass` |  |  | Owner, 20-11-2026: "If CI passes in NRT we autostart". |
| `test_flow.py` | `test_start_does_not_follow_by_itself_when_the_settings_say_so_or_another_commit_waited` |  |  | Start does not follow by itself when the settings say so or another commit waited. |
| `test_flow.py` | `test_the_last_step_waits_until_github_runs_nothing_more` |  |  | Owner, 20-11-2026: step 9 had its check while the wiki still ran on GitHub, git pull could be pressed while jobs still ran, and the tool said finished while git pull was still to press. |
| `test_main_window.py` | `test_every_widget_keeps_qts_window_method` |  |  | An attribute named window on a widget hides QWidget.window(), which the suite's tooltip calls on the widget it is shown for: hovering the build indicator stopped the app that way. |
| `test_main_window.py` | `test_without_notify_send_the_tray_icon_notifies` |  |  | A desktop without notify-send: the notification comes from the tray icon instead (owner, 28-10-2026). |
| `test_main_window.py` | `test_tooltip_over_the_build_indicator` |  |  | Tooltip over the build indicator. |
| `test_main_window.py` | `test_the_header_is_a_row_of_pills` |  |  | Refresh, GitHub's build, its API requests left and GitHub status: pills as in the apps' headers, all as wide as the widest (owner, 20-10-2026). |
| `test_main_window.py` | `test_selection_is_a_teal_outline` |  |  | A selected cell and the focused input field: a rounded outline in Nexus's teal on a transparent background, not the desktop's solid highlight (rendered: the cell's middle keeps the table's own background). |
| `test_main_window.py` | `test_a_second_launch_opens_no_window` |  |  | A double-click on the Desktop icon starts the app twice: the second launch hands over to the first. |
| `test_main_window.py` | `test_the_settings_of_the_earlier_name_are_taken_over` |  |  | Nexus Releases' settings (nexus-releases, until 30-10-2026) become the Nexus Release Tool's, once. |
| `test_main_window.py` | `test_own_settings_are_never_replaced` |  |  | Own settings are never replaced. |
| `test_main_window.py` | `test_one_output_tab` |  |  | Commands, the command line with its output, is the one output tab after the steps (owner, 01-11-2026: the Logs tab was mostly empty): what a step writes shows there under a line that names the step, and Commands opens when the step that wrote is the tab open (not for Remove suite, whose lines come while you click). |
| `test_main_window.py` | `test_a_step_offers_its_commands` |  |  | A step offers its commands. |
| `test_main_window.py` | `test_github_status_is_read_from_the_status_page` |  |  | Github status is read from the status page. |
| `test_main_window.py` | `test_github_status_is_a_pill_that_opens_the_status_page` |  |  | Green while GitHub is up, red while githubstatus.com reports a problem, gray while not known; a click opens https://www.githubstatus.com/ (owner, 19-10-2026). |
| `test_main_window.py` | `test_claude_usage_counts_each_answer_once` |  |  | Today's tokens and the last 5 hours' from Claude Code's transcripts, subagents' included; an answer of several parts counts once, Claude Code's own notes (<synthetic>) and other lines not at all. |
| `test_main_window.py` | `test_claude_usage_is_a_pill_that_opens_the_usage_page` |  |  | Claude tokens today (the blue edge every neutral pill has, owner 26-10-2026), hidden without Claude Code; a click opens Claude's usage page. |
| `test_main_window.py` | `test_the_window_has_nexus_design` |  |  | A Nexus app, not a suite's (owner, 26-10-2026): create_app() puts Nexus's theme on the application (ink, silver, teal: nexus/docs/stylesheets/nexus.css), the widgets draw with it, and the icon is the Nexus drawing. |
| `test_main_window.py` | `test_the_icons_are_the_nexus_drawing` |  |  | The app's icon and its menu icon are the Nexus drawing at 512 and 128 px, square. |
| `test_main_window.py` | `test_remove_suite_runs_check_release_remove_on_the_board` |  |  | Remove suite (owner, 15-11-2026): check-release.sh remove in a terminal, on the board. |
| `test_main_window.py` | `test_an_old_portal_video_holds_the_release` |  |  | An orange banner with Record new video now while the wiki's Portal Tour is older than the portal, and Start new release off until it is recorded (owner, 15-11-2026). |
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

44 tests in 5 files.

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
| `test_engine_setup.py` | `test_the_engine_lives_in_the_data_folder_outside_the_checkout` |  |  | The engine lives in the data folder outside the checkout. |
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
| `test_player.py` | `test_without_an_output_nothing_plays_and_the_end_is_said_at_once` |  |  | Without an output nothing plays and the end is said at once. |
| `test_speech.py` | `test_the_engine_starts_speaks_saves_and_quits` |  |  | The engine starts speaks saves and quits. |
| `test_speech.py` | `test_an_engine_that_ends_by_itself_is_said` |  |  | An engine that ends by itself is said. |
| `test_speech.py` | `test_an_engine_that_cannot_start_is_said` |  |  | An engine that cannot start is said. |

## dev/textcheck

19 tests in 2 files.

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

## portal

234 tests in 18 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_batteries.py` | `test_read_gives_each_device_with_a_battery_and_leaves_out_the_supply_and_line_power` |  |  | Read gives each device with a battery and leaves out the supply and line power. |
| `test_batteries.py` | `test_read_without_upower_gives_nothing` |  |  | Read without upower gives nothing. |
| `test_batteries.py` | `test_device_reads_the_kind_from_upowers_type` |  |  | Device reads the kind from upowers type. |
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
| `test_bigpicture.py` | `test_view_has_a_tile_per_app_and_shows_each_state` |  |  | View has a tile per app and shows each state. |
| `test_bigpicture.py` | `test_the_view_is_the_window_with_the_suites_name_and_its_icon` |  |  | One view (owner, 01-11-2026): the window's central widget, the header with the suite's icon as high as the title and the line under it (owner, 02-12-2026), the suite's name as the title with the stage. |
| `test_bigpicture.py` | `test_the_logo_plays_the_portal_tour_and_the_book_opens_the_wiki` |  |  | Owner, 14-11-2026: the icon plays the Portal Tour in the portal (the wiki's video), the book beside the name opens the wiki (owner, 29-11-2026: the name itself no longer does); a tour that cannot be played opens the wiki's Portal Tour page in the browser. |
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
| `test_bigpicture.py` | `test_the_header_has_big_symbols_under_the_icon_and_the_status` |  |  | Big symbols in place of the pills (owner, 05-11-2026): all the same square size, their row under the suite's icon from the left edge (owner, 02-12-2026), the wiki and the website first and the changelog last, the status' line between the icon and the row; ☰ at the top right, level with the title, then minimize (owner, 25-11-2026) and the close symbol in the corner (owner, 12-11-2026). |
| `test_bigpicture.py` | `test_a_symbols_badge_and_its_disabled_look` |  |  | The badge holds a short figure; a disabled symbol draws its glyph muted, an enabled one in the theme's text. |
| `test_bigpicture.py` | `test_the_symbols_and_the_pills_work_as_before` |  |  | The symbols and the pills work as before. |
| `test_bigpicture.py` | `test_the_focus_reaches_the_symbols_and_back_with_the_controller` |  |  | The focus reaches the symbols and back with the controller. |
| `test_bigpicture.py` | `test_the_settings_page_holds_the_settings` |  |  | The Settings page behind ☰ (owner, 04-11-2026, as the Windows Portable Suite's portal): the ☰ pill or the controller's ☰ button shows it in place of the category strip and the tiles, under the same header; its pills (Desktop icons, Sound, the music and its track, the theme, the wallpaper, the clock, the weather and the touchpad, owner 05-11-2026 and 14-11-2026), each with a short line, work as before; B, Escape or ☰ again go back to the tiles. |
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
| `test_bigpicture.py` | `test_the_view_scales_down_for_a_handheld_screen` |  |  | The view scales down for a handheld screen. |
| `test_bigpicture.py` | `test_the_weather_symbol_fits_its_place_at_every_screen_scale` |  |  | The symbol is as large as a line of text at every scale of the screen (owner, 24-11-2026: at 150 % on a 3840 px wide screen it was drawn 1.5 times too large and cut off). |
| `test_bigpicture.py` | `test_each_category_keeps_its_own_columns` |  |  | Each category keeps its own columns. |
| `test_bigpicture.py` | `test_r3_toggles_the_on_screen_keyboard_in_a_dialog_too` |  |  | R3 (owner, 05-11-2026): Windows' touch keyboard, also while a question or the file dialog is open, where text is typed; when the desktop has none, the window says what to do. |
| `test_bigpicture.py` | `test_every_controller_action_plays_the_short_sound` |  |  | blob.wav on every controller action (owner, 05-11-2026), not on the button that skips the intro, and not with the Sound setting off. |
| `test_bigpicture.py` | `test_keys_and_clicks_play_the_short_sound_too` |  |  | The short sound on every action whatever it comes from (owner, 05-11-2026): a key that acts, a click on a tile or a symbol, the shortcuts, and a controller Steam turns into keys; not on a key that does nothing, a held key's repeats, a click on the room around the tiles or on text that only shows, and once for a click. |
| `test_bigpicture.py` | `test_the_key_that_skips_the_intro_is_silent` |  |  | The key that skips the intro is silent. |
| `test_bigpicture.py` | `test_the_settings_page_scrolls_to_the_pill_with_the_focus` |  |  | Seven settings do not fit a handheld's screen (1280 x 720): the page scrolls, and the focus takes it along. |
| `test_changelog.py` | `test_entries_join_wrapped_lines_and_keep_paragraphs` |  |  | Entries join wrapped lines and keep paragraphs. |
| `test_changelog.py` | `test_only_added_fixed_and_breaking_are_shown` |  |  | Owner, 29-11-2026: the release lines with the pins stay out. |
| `test_changelog.py` | `test_the_release_stamp_is_the_versions_release_entry` |  |  | The release stamp is the versions release entry. |
| `test_changelog.py` | `test_an_unreadable_changelog_is_empty` |  |  | An unreadable changelog is empty. |
| `test_changelog.py` | `test_the_title_row_has_the_info_the_installed_count_and_the_notice` |  |  | After the title and the stage (owner, 02-12-2026): the "i" and the installed count, each in a white box as high as the stage's, then the updates' notice. |
| `test_changelog.py` | `test_the_info_names_the_version_and_its_release_date` |  |  | The info names the version and its release date. |
| `test_changelog.py` | `test_the_globe_opens_the_website` |  |  | The globe opens the website. |
| `test_changelog.py` | `test_the_changelog_is_always_orange` |  |  | Orange whether opened or not (owner, 02-12-2026), the wiki and the website in the theme's text. |
| `test_changelog.py` | `test_the_changelog_shows_the_portal_then_the_apps_newest_first` |  |  | The changelog shows the portal then the apps newest first. |
| `test_desktop_icons.py` | `test_add_and_remove_only_the_apps_icons` |  |  | Add and remove only the apps icons. |
| `test_desktop_icons.py` | `test_an_icon_without_a_menu_entry_is_not_the_suites` |  |  | An icon without a menu entry is not the suites. |
| `test_desktop_icons.py` | `test_no_menu_or_desktop_folder` |  |  | No menu or desktop folder. |
| `test_desktop_icons.py` | `test_the_menu_is_the_suites_folder_of_the_start_menu` |  |  | The menu is the suites folder of the start menu. |
| `test_desktop_icons.py` | `test_the_desktop_is_the_folder_windows_names` |  |  | Windows says where the Desktop is (it may be moved); elsewhere, and when Windows has no answer, ~/Desktop. |
| `test_desktop_icons.py` | `test_remove_leaves_the_shortcuts_the_user_chose` |  |  | Remove leaves the shortcuts the user chose. |
| `test_desktop_icons.py` | `test_a_shortcut_starts_the_tiles_program` |  |  | Named after the tile, for the program of its launch command with its arguments (owner, 02-12-2026); none while that program is not there. |
| `test_desktop_icons.py` | `test_a_launch_command_is_read_as_windows_writes_it` |  |  | A backslash is part of a path, quotes hold a path with spaces, and %VARIABLES% are filled in for the program only. |
| `test_keyboard.py` | `test_r3_shows_the_keyboard_and_hides_it_again` |  |  | R3 shows the keyboard and hides it again. |
| `test_keyboard.py` | `test_a_host_that_does_not_run_is_started_and_asked_again` |  |  | A host that does not run is started and asked again. |
| `test_keyboard.py` | `test_a_host_that_never_answers_is_said_once` |  |  | A host that never answers is said once. |
| `test_keyboard.py` | `test_r3_while_the_host_wakes_up_does_nothing` |  |  | R3 while the host wakes up does nothing. |
| `test_keyboard.py` | `test_a_windows_without_a_touch_keyboard_says_so` |  |  | A windows without a touch keyboard says so. |
| `test_manifest.py` | `test_required_apps_first_check_before_the_others` |  |  | Required apps first check before the others. |
| `test_manifest.py` | `test_an_app_of_quickfixes_has_a_tile_per_quickfix` |  |  | An app of quickfixes has a tile per quickfix. |
| `test_manifest.py` | `test_rejects_a_bad_quickfix` |  |  | Rejects a bad quickfix. |
| `test_manifest.py` | `test_required_first_then_file_order` |  |  | Required first then file order. |
| `test_manifest.py` | `test_rejects` |  |  | Rejects. |
| `test_manifest.py` | `test_a_withdrawn_release` |  |  | A withdrawn release. |
| `test_manifest.py` | `test_board_change_text` |  |  | What an app changes on the board, for its tooltip and the box at the top of its wiki chapter: one line of plain sentences, however the manifest wraps it; "" in a manifest from before it. |
| `test_manifest.py` | `test_a_category_for_its_tab` |  |  | A category for its tab. |
| `test_manifest.py` | `test_no_development_tab_but_earlier_manifests_still_read` |  |  | The Development tab went with the checkout-only apps (owner, 27-10-2026). |
| `test_manifest.py` | `test_shipped_manifest_has_a_category_for_every_app` |  |  | Shipped manifest has a category for every app. |
| `test_manifest.py` | `test_a_manifest_without_apps_is_a_suite_without_apps_yet` |  |  | A manifest without apps is a suite without apps yet. |
| `test_manifest.py` | `test_short_name_for_the_tile` |  |  | Short name for the tile. |
| `test_manifest.py` | `test_bad_sha_and_toml` |  |  | Bad sha and toml. |
| `test_manifest.py` | `test_shipped_manifest_lists_every_app_with_board_test_first` |  |  | Shipped manifest lists every app with board test first. |
| `test_manifest.py` | `test_shipped_manifest_install_scripts_exist` |  |  | Shipped manifest install scripts exist. |
| `test_manifest.py` | `test_board_changing_apps_are_marked` |  |  | Board changing apps are marked. |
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
| `test_shortcuts.py` | `test_the_weather_opens_its_forecast_in_brave` |  |  | A click on the weather (owner, 24-11-2026): the place's forecast at wttr.in, a page without ads, by its coordinates, in a window of Brave Browser. |
| `test_shortcuts.py` | `test_brave_is_found_as_windows_finds_a_program` |  |  | The App Paths entry of brave.exe (only read); nothing off Windows, and no entry for a name nobody has. |
| `test_shortcuts.py` | `test_github_opens_in_the_browser_windows_opens_an_address_with` |  |  | Github opens in the browser windows opens an address with. |
| `test_shortcuts.py` | `test_the_settings_are_pages_of_windows_settings` |  |  | The settings are pages of windows settings. |
| `test_shortcuts.py` | `test_the_screenshot_app_is_snipping_tool` |  |  | Windows' Snipping Tool (owner, 02-12-2026), by its App Paths entry; without it, what is looked for. |
| `test_sources.py` | `test_expected_sha256` |  |  | Expected sha256. |
| `test_sources.py` | `test_release_download_verified_with_sha256sums` |  |  | Release download verified with sha256sums. |
| `test_sources.py` | `test_pinned_sha256_wins_and_mismatch_refuses` |  |  | Pinned sha256 wins and mismatch refuses. |
| `test_sources.py` | `test_the_portal_update_keeps_its_zip_beside_the_folder` |  |  | The portal's own update (owner, 04-11-2026): checked against SHA256SUMS (or the sha256 given), unpacked into <work>/<tag> with <tag>.zip beside it, so install.ps1 records the build; the folder is emptied first. |
| `test_sources.py` | `test_download_errors` |  |  | Download errors. |
| `test_sources.py` | `test_wrong_top_folder` |  |  | Wrong top folder. |
| `test_sources.py` | `test_safe_extract_refuses_escapes` |  |  | Safe extract refuses escapes. |
| `test_sources.py` | `test_safe_extract_refuses_escapes_from_a_zip` |  |  | Safe extract refuses escapes from a zip. |
| `test_sources.py` | `test_safe_extract_refuses_links_out` |  |  | Safe extract refuses links out. |
| `test_sources.py` | `test_prune_keeps_only_the_installed_release` |  |  | Prune keeps only the installed release. |
| `test_sources.py` | `test_is_installed` |  |  | Is installed. |
| `test_sources.py` | `test_records_round_trip` |  |  | Records round trip. |
| `test_sources.py` | `test_records_follow_an_app_renamed_in_the_suite` |  |  | A copy installed under an app's old key (ace-queues) is recorded under its new key (ace) with its tag's prefix renamed, so the portal neither asks for a reinstall nor offers the version it has as an update. |
| `test_sources.py` | `test_records_follow_an_app_renamed_twice` |  |  | demo-tool became dtool, then mtool: a record under either earlier key moves to mtool. |
| `test_state_dir.py` | `test_the_state_folder_is_the_portals_folder_in_the_suites` |  |  | The state folder is the portals folder in the suites. |
| `test_status.py` | `test_the_clock_reads_as_the_owner_wrote_it` |  |  | The clock reads as the owner wrote it. |
| `test_status.py` | `test_the_line_has_the_load_from_the_second_sample` |  |  | The line has the load from the second sample. |
| `test_status.py` | `test_the_gpu_load_from_the_engine_time_without_a_load_sensor` |  |  | A stock Cyan Skillfish kernel has no gpu_busy_percent: the engine time of this user's GPU clients counts. |
| `test_status.py` | `test_the_patched_gpu_metrics_count_only_when_mounted` |  |  | The patched gpu metrics count only when mounted. |
| `test_status.py` | `test_what_the_system_does_not_report_is_left_out` |  |  | What the system does not report is left out. |
| `test_status.py` | `test_the_clock_as_the_settings_set_it` |  |  | The Settings page's clock (owner, 05-11-2026): 12 or 24 hours, the seconds, the board's zone, CET or UTC. |
| `test_status.py` | `test_the_loads_without_the_clock` |  |  | The window samples the loads every 2 s and draws the clock every second: loads() is the line's first part. |
| `test_sysinfo.py` | `test_the_owners_board` |  |  | The owners board. |
| `test_sysinfo.py` | `test_two_gpus_a_sata_drive_and_a_usb_stick` |  |  | Two gpus a sata drive and a usb stick. |
| `test_sysinfo.py` | `test_nothing_reported_leaves_the_sections_out` |  |  | Nothing reported leaves the sections out. |
| `test_sysinfo.py` | `test_the_question_goes_to_powershell_and_a_failure_is_an_empty_answer` |  |  | The question goes to powershell and a failure is an empty answer. |
| `test_sysinfo.py` | `test_nothing_of_one_device_or_one_user_is_asked` |  |  | No serial number, no MAC or IP address, no host or user name in the question; a device's ID is cut down to its vendor and product numbers inside PowerShell. |
| `test_sysinfo.py` | `test_this_machine_answers` |  |  | On Windows the machine itself is asked once; elsewhere nothing is started and the answer is empty. |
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
| `test_window.py` | `test_bazzite_test_first_without_uninstall` |  |  | Bazzite test first without uninstall. |
| `test_window.py` | `test_every_app_has_its_icon` |  |  | Every app has its icon. |
| `test_window.py` | `test_the_quickfixes_are_tiles_of_their_own` |  |  | Win Quickfix: a tile per quickfix in System, none of its own (owner, 15-11-2026); each opens its quickfix, and the board warning names the quickfix that changes the board. |
| `test_window.py` | `test_a_quickfixes_tile_installs_its_app` |  |  | Reinstall on a quickfix's tile reinstalls Win Quickfix: one install, recorded under the app's key. |
| `test_window.py` | `test_open_menu_shows_each_window_icon` |  |  | An app opened two ways lists both, each with an icon: its own from LAUNCH_ICON_FILES, else the app's. |
| `test_window.py` | `test_an_app_without_an_icon_file_still_has_a_tile` |  |  | An app without an icon file still has a tile. |
| `test_window.py` | `test_short_names_drop_the_suite_prefix` |  |  | Short names drop the suite prefix. |
| `test_window.py` | `test_a_tile_opens_only_an_installed_program` |  |  | A tile opens only an installed program. |
| `test_window.py` | `test_icon_is_greyed_until_installed` |  |  | Icon is greyed until installed. |
| `test_window.py` | `test_board_warning_under_the_icon` |  |  | Board warning under the icon. |
| `test_window.py` | `test_states_follow_detection_and_records` |  |  | States follow detection and records. |
| `test_window.py` | `test_bazzite_test_has_only_reinstall` |  |  | With the arrow into a tray, as every app (owner, 14-10-2026), and the version it reinstalls. |
| `test_window.py` | `test_board_change_needs_confirmation` |  |  | Board change needs confirmation. |
| `test_window.py` | `test_no_warning_for_board_test` |  |  | No warning for board test. |
| `test_window.py` | `test_install_success_records_tag` |  |  | Install success records tag. |
| `test_window.py` | `test_failed_install_warns_and_records_nothing` |  |  | Failed install warns and records nothing. |
| `test_window.py` | `test_uninstall_forgets_release` |  |  | Uninstall forgets release. |
| `test_window.py` | `test_closed_terminal_can_be_abandoned` |  |  | Closed terminal can be abandoned. |
| `test_window.py` | `test_ps_line_quotes_the_folder_and_checks_each_command` |  |  | Ps line quotes the folder and checks each command. |
| `test_window.py` | `test_red_dot_and_count_for_updates` |  |  | Red dot and count for updates. |
| `test_window.py` | `test_the_installed_line_counts_installed_of_listed` |  |  | Installed apps: installed / listed, a withdrawn app not counted (owner, 21-10-2026). |
| `test_window.py` | `test_install_all_updates_one_after_the_other` |  |  | Install all updates: one question for every app the notice names (owner, 21-10-2026), with the board warning when one changes the board; then each in its own terminal, the next only when the one before ended (an installer still running holds the batch); one message at the end names those that failed. |
| `test_window.py` | `test_stop_waiting_ends_the_batch` |  |  | Stop waiting ends the batch. |
| `test_window.py` | `test_install_all_apps_is_a_symbol_that_fills_the_open_category` |  |  | Install all apps (owner, 26-10-2026; in the header since the tabs went, 01-11-2026, a big symbol since 05-11-2026, the number of apps of the open category not installed yet in its tooltip). |
| `test_window.py` | `test_no_updates_no_batch` |  |  | No updates no batch. |
| `test_window.py` | `test_updates_outside_the_suite` |  |  | On the app's tile, in orange (owner, 02-12-2026: the orange notice beside the category strip is gone). |
| `test_window.py` | `test_circular_arrow_and_count_for_reinstalls` |  |  | Circular arrow and count for reinstalls. |
| `test_window.py` | `test_not_installed_and_withdrawn_need_no_reinstall` |  |  | Not installed and withdrawn need no reinstall. |
| `test_window.py` | `test_local_build_banner` |  |  | Local build banner. |
| `test_window.py` | `test_the_portal_downloads_progress_reads_the_zip_coming_in` |  |  | The download writes <tag>.zip.part (sources.fetch_portal); the progress read <tag>.tar.gz.part and showed nothing. |
| `test_window.py` | `test_newer_portal_release_is_offered` |  |  | The orange banner beside the category strip (owner, 04-11-2026, as the Windows Portable Suite's portal); a click on it updates the portal, as Y does. |
| `test_window.py` | `test_a_new_build_of_this_version_is_offered` |  |  | A release built again under the portal's own version (owner, 03-11-2026): offered when its tarball's sha256 differs from the build this portal came from; not from a checkout, not for the same build. |
| `test_window.py` | `test_a_download_counts_its_megabytes` |  |  | The tile says how far a download is (owner, 03-11-2026: Downloading… for a 90 MB release looked like a hang): the part file's size, read every PROGRESS_MS while the job runs. |
| `test_window.py` | `test_the_exit_asks_nothing` |  |  | Escape (B) and the close symbol close the portal without a question (owner, 12-11-2026). |
| `test_window.py` | `test_the_desktops_close_asks_only_while_something_runs` |  |  | The desktops close asks only while something runs. |
| `test_window.py` | `test_a_shortcut_starts_its_program` |  |  | The header's shortcuts (owner, 12-11-2026): the file manager, Steam, Discord, YouTube and Twitch in Brave Browser, GitHub, Windows' Bluetooth, network, sound and display settings, and Snipping Tool (owner, 02-12-2026). |
| `test_window.py` | `test_a_key_for_each_controller_action` |  |  | Steam's desktop layout turns a pad's buttons into keys (owner, 05-11-2026): U, S, K and M do what Y, ☰, R3 and X do, for the buttons it gives no key of their own. |
| `test_window.py` | `test_the_s_key_opens_the_settings` |  |  | The s key opens the settings. |
| `test_window.py` | `test_the_arrow_keys_move_between_a_questions_buttons` |  |  | With Steam's desktop layout a controller is the arrow keys and Enter: Qt's questions take them as they are. |
| `test_window.py` | `test_no_portal_offer_when_not_newer_or_offline` |  |  | No portal offer when not newer or offline. |
| `test_window.py` | `test_tiles_flow_in_file_order` |  |  | Tiles flow in file order. |
| `test_window.py` | `test_a_category_per_tab_in_order` |  |  | A category per tab in order. |
| `test_window.py` | `test_bazzite_test_is_the_first_tile_on_sustainable` |  |  | Board Test is pinned as the first tile on Sustainable (owner, 20-10-2026). |
| `test_window.py` | `test_the_portal_always_opens_on_the_first_category` |  |  | Whatever category was open last (owner, 20-10-2026). |
| `test_window.py` | `test_a_line_of_the_notice_goes_to_the_tile_of_its_app` |  |  | A line of the notice goes to the tile of its app. |
| `test_window.py` | `test_the_tools_of_the_development_tab_are_in_system` |  |  | No Development tab (owner, 27-10-2026). |
| `test_window.py` | `test_no_category_without_its_apps` |  |  | No category without its apps. |
| `test_window.py` | `test_portal_offer_names_the_app_updates` |  |  | Portal offer names the app updates. |
| `test_window.py` | `test_y_downloads_checks_and_installs_the_portal_then_restarts` |  |  | Y (or the banner) while a newer portal is out (owner, 04-11-2026, as the Windows Portable Suite's portal): its zip downloaded and checked, unpacked with the zip beside it (install.ps1 records the build), then the portal closes and a PowerShell window runs its install.ps1 and starts the new portal. |
| `test_window.py` | `test_the_restart_line_runs_the_installer_after_the_portal_has_ended` |  |  | The restart line runs the installer after the portal has ended. |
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
| `test_window.py` | `test_the_header_is_an_apps_header_with_symbols` |  |  | The suite's icon, spanning the name, ☰ and the close symbol at the top right and the row of big symbols (owner, 05-11-2026, in place of the pills): Refresh, Sys info, Install all apps and Install all updates, then the shortcuts (owner, 12-11-2026): Files, Steam, Discord, YouTube, Twitch, GitHub, Bluetooth, Network, Volume, Screen and Screenshot (owner, 02-12-2026), what each does in its tooltip, between the wiki and the website and the changelog (owner, 02-12-2026). |
| `test_window.py` | `test_the_sys_info_symbol_opens_one_window_read_each_time` |  |  | Sys info (owner, 20-10-2026): a small window with what the system reports, read again each time it opens; Copy puts it on the clipboard as text. |
| `test_window.py` | `test_the_wallpaper` |  |  | A picture of at least 1920 x 1080 in 16:9 becomes the wallpaper (a copy in the portal's state folder); another is refused, with the rules (owner, 20-10-2026). |
| `test_window.py` | `test_the_example_wallpaper` |  |  | The portal ships an example wallpaper (owner, 20-10-2026) and starts with it (owner, 15-11-2026): it is the wallpaper until the user chooses a picture of their own or none, and No wallpaper is remembered. |
| `test_window.py` | `test_the_wallpapers_used_before` |  |  | The portal remembers where the last 10 wallpapers came from, newest first and each once, and offers them again in the Wallpaper pill's menu (owner, 20-10-2026): the current one ticked, one moved or deleted grayed out. |
| `test_window.py` | `test_the_wallpapers_transparency` |  |  | A slider in the Wallpaper pill's menu sets how much of the theme's color lies over the picture, while it moves and for the next start (owner, 20-10-2026): 60 % at first, as before, up to 90 %; off without a wallpaper. |
| `test_window.py` | `test_a_running_app_comes_to_the_front_without_a_second_warning` |  |  | Pressing the tile of an app that runs (behind the portal) starts it again, which asks it to show itself, and the portal lets it take the front each time. |
| `test_window.py` | `test_the_clock_pill_sets_the_hours_the_seconds_and_the_zone` |  |  | The clock pill sets the hours the seconds and the zone. |
| `test_window.py` | `test_the_status_is_one_line` |  |  | One line (owner, 02-12-2026): the weather first with a place chosen (its symbol, the place, the temperature and the sky), then the loads and the date and time; without a place it starts with the loads. |
| `test_window.py` | `test_the_weather_shows_once_a_place_is_chosen` |  |  | No place: no weather, nothing asked. |
| `test_window.py` | `test_a_click_on_the_weather_opens_its_forecast` |  |  | The place's forecast at wttr.in in Brave Browser (owner, 24-11-2026); without Brave the portal says so. |
| `test_window.py` | `test_a_long_place_name_ends_in_an_ellipsis_on_its_pill` |  |  | A long place name ends in an ellipsis on its pill. |
| `test_window.py` | `test_the_touchpad_moves_the_pointer_only_while_the_portal_has_the_focus` |  |  | The touchpad moves the pointer only while the portal has the focus. |
| `test_window.py` | `test_the_touchpad_pill_steps_through_the_speeds` |  |  | The Touchpad pill (owner, 05-11-2026): a click for the next speed, at once and kept, round to the slowest. |
| `test_window.py` | `test_minimize_hides_the_portal_in_the_tray` |  |  | The minimize symbol (owner, 25-11-2026): the portal hides and its icon shows in the system tray; a click on that icon, or a second launch, brings the portal back as it was, and the tray icon goes. |
| `test_window.py` | `test_an_unexpected_error_while_preparing_frees_the_window` |  |  | An unexpected error while preparing frees the window. |

## tools

246 tests in 43 files.

| File | Test | Cases | Time | What it checks |
|---|---|---|---|---|
| `test_all_tests.py` | `test_the_list_is_written_from_the_tests` |  |  | The list is written from the tests. |
| `test_all_tests.py` | `test_the_cases_and_times_of_a_run_stay_until_the_next_one` |  |  | Written again without a run, the file keeps what a run gave it: only the tests themselves change it. |
| `test_all_tests.py` | `test_the_suites_list_is_its_tests` |  |  | ALL-TESTS.md is what tools/all_tests.py writes from the tests now: run it after a test is added, renamed or removed (Nexus Release Tool's Commit does). |
| `test_all_tests.py` | `test_the_wiki_shows_it_under_development` |  |  | The wiki shows it under development. |
| `test_apply_design.py` | `test_the_mock_is_written_into_the_stylesheet_and_emptied` |  |  | The mock is written into the stylesheet and emptied. |
| `test_apply_design.py` | `test_an_empty_or_missing_mock_changes_nothing` |  |  | An empty or missing mock changes nothing. |
| `test_apply_design.py` | `test_main_names_the_files_it_wrote` |  |  | Main names the files it wrote. |
| `test_build_release.py` | `test_an_app_with_build_info_layout` |  |  | An app with build info layout. |
| `test_build_release.py` | `test_modes_and_owner` |  |  | Modes and owner. |
| `test_build_release.py` | `test_sums_and_notes` |  |  | Sums and notes. |
| `test_build_release.py` | `test_reproducible` |  |  | Reproducible. |
| `test_build_release.py` | `test_version_must_match` |  |  | Version must match. |
| `test_build_release.py` | `test_an_apps_release_has_the_standard_layout_and_omits_suite_marker` |  |  | An app that is not required: its .standalone marker and its tests stay out of the release. |
| `test_build_release.py` | `test_native_wheel_is_required_and_named` |  |  | Native wheel is required and named. |
| `test_build_release.py` | `test_the_native_wheel_from_a_folder_outside_the_checkout` |  |  | release.yml builds the wheel outside the checkout and names the folder in BC250_NATIVE_WHEEL_DIR: the wheel is taken from there and lands in the app's own wheel folder in the tarball. |
| `test_build_release.py` | `test_checkout_only_app_has_no_release` |  |  | An app with .checkout-only (Nexus Release Tool, Installer Tests) is never built: the marker is refused. |
| `test_build_release.py` | `test_the_portal_is_built_on_windows_only` |  |  | The portal is built on windows only. |
| `test_build_release.py` | `test_a_portal_with_required_apps_is_refused` |  |  | A portal with required apps is refused. |
| `test_build_release.py` | `test_the_portal_zip` |  |  | <tag>.zip unpacks into <tag>/ with program/ (Windows-Suite.exe beside _internal/), install.ps1, LICENSE and THIRD-PARTY-NOTICES.txt; the notes say how to install it in PowerShell. |
| `test_build_release.py` | `test_the_portal_zip_is_reproducible` |  |  | The portal zip is reproducible. |
| `test_build_release.py` | `test_only_a_portal_release_says_the_stage` |  |  | Only a portal release says the stage. |
| `test_build_release.py` | `test_latest_changes` |  |  | Latest changes. |
| `test_build_release.py` | `test_a_windows_apps_zip` |  |  | An app with install.ps1 is built as the portal is: <tag>.zip with program/ (its EXE_NAME.exe), install.ps1, LICENSE, the notices and its wiki chapter as MANUAL.md. |
| `test_build_release.py` | `test_a_windows_app_is_built_on_windows_only` |  |  | A windows app is built on windows only. |
| `test_build_release.py` | `test_a_windows_app_needs_its_programs_name` |  |  | A windows app needs its programs name. |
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
| `test_check_release.py` | `test_draft_uses_homebrews_gh` |  |  | Draft uses homebrews gh. |
| `test_check_upstream.py` | `test_the_suite_pins_no_upstream_yet` |  |  | Without a check the tool is in step and the report is empty: the weekly workflow opens no issue. |
| `test_check_upstream.py` | `test_a_pin_is_read_from_the_apps_files` |  |  | A module's constants without importing it, and a script's value or the default of its ${NAME:-value}. |
| `test_check_upstream.py` | `test_exit_codes` |  |  | Exit codes. |
| `test_check_upstream.py` | `test_a_newer_release_moves_a_pin` |  |  | A newer release moves a pin. |
| `test_check_upstream.py` | `test_a_prefix_takes_its_own_tags_only` |  |  | A prefix takes its own tags only. |
| `test_check_upstream.py` | `test_the_report_for_the_issue` |  |  | The report for the issue. |
| `test_check_upstream.py` | `test_a_higher_build_number_is_newer` |  |  | A higher build number is newer. |
| `test_check_upstream.py` | `test_a_build_published_later_is_newer` |  |  | A build published later is newer. |
| `test_check_upstream.py` | `test_the_pinned_asset` |  |  | The pinned asset. |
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
| `test_ci_local.py` | `test_the_installer_tests_run_in_a_copy_of_their_own` |  |  | The installers copy an app's folder with tar, which stopped when the app's tests wrote in it beside them (xenia.sh, 28-11-2026). |
| `test_ci_local.py` | `test_a_matrix_from_a_plan_job_is_read_by_running_it` |  |  | ci.yml's pytest matrix is the plan job's output (tools/ci_matrix.py, fromJSON): the plan job's steps run here and their $GITHUB_OUTPUT lines give the entries; the plan job itself is a job too. |
| `test_ci_local.py` | `test_a_job_the_plan_leaves_out_is_not_run_and_its_outputs_reach_the_steps` |  |  | ci.yml's plan job names what a push runs (tools/ci_matrix.py plan): a job whose if compares one of its outputs is skipped when it is false, as on GitHub, and a step reads an output as its text. |
| `test_ci_local.py` | `test_expressions_and_selection` |  |  | Expressions and selection. |
| `test_ci_local.py` | `test_requirement_files_follow_includes` |  |  | Requirement files follow includes. |
| `test_ci_local.py` | `test_ci_runs_for_every_branch_push_and_no_tag` |  |  | A push to a branch runs CI, a tag does not (tag-release.sh tags only a commit CI passed). |
| `test_ci_local.py` | `test_only_the_workflows_a_push_starts` |  |  | Without job names, the workflows GitHub starts for the push: ci.yml has no paths filter, so every push. |
| `test_ci_local.py` | `test_a_cache_is_a_hit_only_under_its_key` |  |  | A step that fills a cache (if: cache-hit != 'true') is skipped only when the folder was filled under the same key: when a file its hashFiles names changes, the step runs again, as on GitHub (owner, 20-11-2026: the native job found the FFmpeg of the build.sh before its version changed, and failed). |
| `test_ci_local.py` | `test_a_cached_folder_in_the_checkout_is_kept_between_runs` |  |  | A folder in the checkout that an actions/cache step names (native/target) outlives the copy, which every run makes new, while the key stays the same; another key starts it empty, as on GitHub (owner, 28-11-2026: cargo built every crate again in every run). |
| `test_ci_local.py` | `test_each_job_is_named_as_it_ends` |  |  | A job's line comes when the job ends, not after the jobs before it in the list (owner, 28-11-2026: a long job held back the lines of the jobs after it, and they came at once). |
| `test_ci_matrix.py` | `test_the_pytest_matrix_is_every_folder_with_tests` |  |  | The pytest matrix is every folder with tests. |
| `test_ci_matrix.py` | `test_the_suite_matches_its_workflow_and_the_layout_rule` |  |  | ci.yml reads its matrix from this tool, and the list is what tools/tests/test_layout.py wants: every folder with tests/, core, tools and dev/ among them. |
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
| `test_clean_caches.py` | `test_a_venv_goes_a_week_after_its_last_run` |  |  | A venv goes a week after its last run. |
| `test_clean_caches.py` | `test_a_venv_from_before_the_marks_is_marked_and_stays` |  |  | The first run removes nothing: a venv without a mark may be one a job uses. |
| `test_clean_caches.py` | `test_pytests_folders_go_after_a_day` |  |  | Pytests folders go after a day. |
| `test_clean_caches.py` | `test_a_scratch_folder_goes_when_nothing_in_it_changed_for_six_hours` |  |  | A session that still runs wrote to its folder lately: one new file keeps the whole folder. |
| `test_clean_caches.py` | `test_a_link_is_never_followed_or_removed` |  |  | A link is never followed or removed. |
| `test_clean_caches.py` | `test_the_run_removes_what_it_found_and_a_dry_run_nothing` |  |  | The run removes what it found and a dry run nothing. |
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
| `test_disclaimer.py` | `test_every_wiki_uses_it` |  |  | Every wiki uses it. |
| `test_hang_limit.py` | `test_test_sh_limits_every_run` |  |  | Test sh limits every run. |
| `test_hang_limit.py` | `test_ci_limits_every_pytest_step` |  |  | Ci limits every pytest step. |
| `test_icons.py` | `test_installer_icon_exists` |  |  | Installer icon exists. |
| `test_icons.py` | `test_icon_copies_match_their_category` |  |  | Every copy in icons/categories.toml is its category's icon: run ../tools/sync_icons.py after changing icons/. |
| `test_icons.py` | `test_category_has_every_size` |  |  | WebP for Qt and the wiki; the 128 px one PNG, for menu entries, Steam and notifications. |
| `test_icons.py` | `test_every_app_icon_comes_from_a_category` |  |  | No app icon, portal tile or Big Picture category icon outside icons/categories.toml: one left there keeps an old icon. |
| `test_icons.py` | `test_portal_tabs_follow_the_icon_categories` |  |  | An app's tab in the portal (category in portal/apps.toml) is the category of its icon, and the portal knows every category of icons/ (owner, 27-10-2026: no Development tab; its development icon went with BC-250 Installer Tests to dev/itests on 02-11-2026, where it takes Nexus's). |
| `test_installer_tests.py` | `test_every_app_has_an_installer_test` |  |  | Every app has an installer test. |
| `test_installer_tests.py` | `test_every_portal_entry_and_checkout_tool_has_an_installer_test` |  |  | Every portal entry and checkout tool has an installer test. |
| `test_installer_tests.py` | `test_every_installer_test_is_for_something_that_exists` |  |  | Every installer test is for something that exists. |
| `test_installer_tests.py` | `test_ci_runs_every_installer_test` |  |  | CI's installers job runs the tools/installer-tests/*.sh its plan job names (tools/ci_matrix.py plan): every one it finds on a full run (stage 2, 04-11-2026: a new app's test runs without an edit to the workflow), the helper left out and the release tarballs last; no script is named in the workflow. |
| `test_instance_copies.py` | `test_copies_exist` |  |  | An app with a copy of instance.py has the theme and the exit keys beside it. |
| `test_instance_copies.py` | `test_copy_matches_core` |  |  | Copy matches core. |
| `test_instance_copies.py` | `test_upstream_copy_matches_core` |  |  | Upstream copy matches core. |
| `test_instance_copies.py` | `test_theme_copy_matches_core` |  |  | Theme copy matches core. |
| `test_instance_copies.py` | `test_exit_keys_copy_matches_core` |  |  | Exit keys copy matches core. |
| `test_issue_templates.py` | `test_the_bug_reports_apps_are_the_manifests` |  |  | The bug reports apps are the manifests. |
| `test_layout.py` | `test_packages_sit_at_the_app_root` |  |  | apps/<name>/<package>/__main__.py, never apps/<name>/<folder>/<package>/__main__.py. |
| `test_layout.py` | `test_every_app_has_a_package_and_images_at_its_root` |  |  | Every app has a package and images at its root. |
| `test_layout.py` | `test_every_app_has_an_installer_at_its_root` |  |  | Every app has an installer at its root. |
| `test_layout.py` | `test_installers_take_the_standard_options_and_refuse_an_administrator` |  |  | --no-desktop-shortcut, --uninstall, --uninstall --purge, --help; run as your own user, not as administrator. |
| `test_layout.py` | `test_installers_upgrade_the_python_packages` |  |  | pip install -r with --upgrade: installing again brings each package to the newest version its requirements allow, a security fix within the range included (owner's decision, 13-10-2026). |
| `test_layout.py` | `test_the_suite_names_its_system` |  |  | The suite names its system. |
| `test_layout.py` | `test_the_tags_start_with_the_suites_prefix` |  |  | The suite's release tags are win-<app>-v<x.y.z> and win-portal-v<x.y.z> (owner, 15-11-2026): TAG_PREFIX says bc250-, every pin in apps.toml has it, and no app's key starts with it, so a tag names one app. |
| `test_layout.py` | `test_every_app_has_tests_and_ci_runs_them` |  |  | Every app has tests and ci runs them. |
| `test_layout.py` | `test_the_dev_venv_installs_every_test_folders_requirements` |  |  | requirements-dev.txt at the root, the one venv of ./test.sh and the wiki, takes in the requirements-dev.txt of every folder with tests/. |
| `test_make_design.py` | `test_design_is_up_to_date` |  |  | Design is up to date. |
| `test_make_design.py` | `test_a_text_sample_sits_on_the_backdrop_it_reads_on` |  |  | A text sample sits on the backdrop it reads on. |
| `test_make_design.py` | `test_a_translucent_colour_shows_over_a_checkerboard` |  |  | A translucent colour shows over a checkerboard. |
| `test_make_design.py` | `test_every_colour_of_the_wikis_is_listed` |  |  | Every colour of the wikis is listed. |
| `test_make_design.py` | `test_unlisted_reports_both_directions` |  |  | Unlisted reports both directions. |
| `test_make_design.py` | `test_check_lists_changed_and_unused_samples` |  |  | Check lists changed and unused samples. |
| `test_mkdocs_hooks.py` | `test_webp_copy_keeps_the_picture` |  |  | Webp copy keeps the picture. |
| `test_mkdocs_hooks.py` | `test_pages_point_at_the_copies_only` |  |  | Pages point at the copies only. |
| `test_mkdocs_hooks.py` | `test_only_pictures_a_page_names_are_converted` |  |  | Only pictures a page names are converted. |
| `test_mkdocs_hooks.py` | `test_every_app_chapter_shows_its_icon` |  |  | An app's chapter starts with the app's icon beside its heading (two chapters once lacked it). |
| `test_mkdocs_hooks.py` | `test_every_wiki_page_starts_with_an_icon_or_a_symbol` |  |  | Every page of the wiki starts with an app's icon or a symbol (a page-icon) above its heading (owner, 15-11-2026); the Home page starts with its pictures. |
| `test_mkdocs_hooks.py` | `test_the_next_controller_at_each_portal_release` |  |  | The next controller at each portal release. |
| `test_mkdocs_hooks.py` | `test_the_home_page_gets_the_controller_of_this_release` |  |  | The home page gets the controller of this release. |
| `test_mkdocs_hooks.py` | `test_every_controller_picture_fits_beside_the_board` |  |  | Listed once each, every picture in the folder listed, WebP with transparency at the size of the first. |
| `test_new_app.py` | `test_defaults` |  |  | Defaults. |
| `test_new_app.py` | `test_writes_the_app_and_lists_it_everywhere` |  |  | Writes the app and lists it everywhere. |
| `test_new_app.py` | `test_names_are_the_owners` |  |  | Names are the owners. |
| `test_new_app.py` | `test_refusals` |  |  | Refusals. |
| `test_new_app.py` | `test_a_folder_without_a_portal_is_refused` |  |  | A folder without a portal is refused. |
| `test_new_app.py` | `test_the_help_names_the_steps` |  |  | The help names the steps. |
| `test_new_app.py` | `test_a_nav_by_category_gets_the_app_under_its_category_by_name` |  |  | The BC250 wiki lists the apps by category, by name in each: a new app's line goes where its name belongs. |
| `test_new_app.py` | `test_a_quote_mark_in_the_summary_is_escaped_between_quotes` |  |  | A summary with a quote mark (3.5") left apps.toml unreadable; in the wiki's text it stays as written. |
| `test_new_app.py` | `test_a_categorys_first_app_takes_the_place_of_coming_soon` |  |  | A category without apps says "Coming soon." under its heading, in the nav and on a page of its own: the first app takes the line's place, with the table's head where the page has a table. |
| `test_new_app.py` | `test_the_suites_first_app` |  |  | The suite's own pages while it has no app: the first one gets the tables with it, and its category's placeholder page goes. |
| `test_new_app.py` | `test_the_first_apps_requirements_go_after_the_tools` |  |  | The first apps requirements go after the tools. |
| `test_pin_app.py` | `test_pin_changes_only_that_app` |  |  | Pin changes only that app. |
| `test_pin_app.py` | `test_pin_last_table_and_missing_app` |  |  | Pin last table and missing app. |
| `test_pin_app.py` | `test_pin_adds_the_sha256_line_a_new_app_lacks` |  |  | A new app is listed with its first tag and no sha256 line until that release exists (apps.toml allows it): the pin adds the line after the tag, in its place, and leaves the rest alone. |
| `test_pin_app.py` | `test_main_writes_the_manifest` |  |  | A pin from the command line writes the tag and sha256 lines of portal/apps.toml. |
| `test_portal_icons.py` | `test_the_portal_tile_is_the_suites_icon` |  |  | portal.webp is the suite's own icon, by its pixels at 32 px as below; the other tiles are category icons (tests/test_icons.py). |
| `test_portal_icons.py` | `test_the_wiki_icon_is_the_portals` |  |  | The wiki's logo and favicon (docs/images/wiki-icon.*) are scaled copies of the portal's icon, so they are compared by their pixels at 32 px: they lagged once after the icon changed (seen 16-10-2026). |
| `test_portal_screenshot.py` | `test_the_picture_is_written_and_the_tool_exits_cleanly` |  |  | The tool deletes the window and the application itself, in order, once the picture is saved (03-11-2026: left to the interpreter's exit, the process crashed now and then on the wiki's runner after the picture was written). |
| `test_portal_tour_stamp.py` | `test_the_wikis_portal_tour_was_recorded_from_this_portal` |  |  | The wikis portal tour was recorded from this portal. |
| `test_portal_tour_stamp.py` | `test_the_fingerprint_follows_the_portal_but_not_its_version` |  |  | The fingerprint follows the portal but not its version. |
| `test_portal_tour_stamp.py` | `test_the_fingerprint_follows_the_tiles_but_not_the_pins` |  |  | New tiles need a new video (owner, 15-11-2026); a release, which only moves tags and checksums, does not. |
| `test_publish_release.py` | `test_a_new_release_is_published_with_its_tag_on_the_commit` |  |  | A new release is published with its tag on the commit. |
| `test_publish_release.py` | `test_an_app_release_is_never_latest` |  |  | An app release is never latest. |
| `test_publish_release.py` | `test_a_draft_run_makes_a_draft` |  |  | A draft run makes a draft. |
| `test_publish_release.py` | `test_a_draft_there_already_is_made_anew` |  |  | A draft there already is made anew. |
| `test_publish_release.py` | `test_a_release_out_already_is_left_alone_by_a_draft_run` |  |  | A release out already is left alone by a draft run. |
| `test_publish_release.py` | `test_a_tag_pushed_again_uploads_the_assets_again` |  |  | A tag pushed again uploads the assets again. |
| `test_publish_release.py` | `test_the_portals_zip_is_its_asset` |  |  | The portal's release is a zip with Windows-Suite.exe (build_release.py); an app's is a tarball. |
| `test_readme_badges.py` | `test_every_readme_has_its_badges` |  |  | Every readme has its badges. |
| `test_release_commit.py` | `test_a_release_commit_as_the_nexus_release_tool_writes_it` |  |  | A release commit as the nexus release tool writes it. |
| `test_release_commit.py` | `test_anything_more_is_not_a_release_commit` |  |  | Anything more is not a release commit. |
| `test_release_commit.py` | `test_a_changed_file_that_holds_no_version_copy` |  |  | A changed file that holds no version copy. |
| `test_release_commit.py` | `test_a_merge_or_an_unknown_parent_is_not` |  |  | A merge or an unknown parent is not. |
| `test_script_help.py` | `test_help_is_the_header_comment` |  |  | Help is the header comment. |
| `test_script_help.py` | `test_the_tools_scripts_print_their_header_as_help` |  |  | tools/*.sh with --help print the comment under the SPDX line, and do nothing else. |
| `test_script_help.py` | `test_the_release_and_tour_scripts_have_help` |  |  | The release and tour scripts have help. |
| `test_spdx.py` | `test_every_text_file_opens_with_its_license_line` |  |  | Every text file opens with its license line. |
| `test_spdx.py` | `test_the_line_may_follow_a_shebang_or_front_matter` |  |  | The line may follow a shebang or front matter. |
| `test_stage.py` | `test_readme_and_wiki_follow_the_portal_stage` |  |  | Readme and wiki follow the portal stage. |
| `test_stage_app.py` | `test_stage_keeps_sources_and_drops_build_output` |  |  | Stage keeps sources and drops build output. |
| `test_stage_app.py` | `test_uses_core_stays_out_of_the_skipped_folders` |  |  | cargo's target is not walked: its folders come and go during a build, and one that was gone failed the walk. |
| `test_suite_release.py` | `test_a_tag_pushed_by_hand_is_that_release_published_at_once` |  |  | A tag pushed by hand is that release published at once. |
| `test_suite_release.py` | `test_a_nexus_release_brings_the_unreleased_pins_and_a_draft_portal` |  |  | A nexus release brings the unreleased pins and a draft portal. |
| `test_suite_release.py` | `test_a_withdrawn_app_is_not_built` |  |  | A withdrawn app is not built. |
| `test_suite_release.py` | `test_a_portal_out_already_releases_nothing_but_apps_need_a_bump` |  |  | A portal out already releases nothing but apps need a bump. |
| `test_suite_release.py` | `test_only_the_portal_a_withdrawal_for_instance` |  |  | Only the portal a withdrawal for instance. |
| `test_suite_release.py` | `test_pin_sets_only_the_sha256_line_of_that_app` |  |  | Pin sets only the sha256 line of that app. |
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
| `test_tour_frames.py` | `test_the_video_size_is_the_layout_times_its_multiple` |  |  | The video size is the layout times its multiple. |
| `test_tour_frames.py` | `test_the_home_is_a_temp_folder_with_one_screen_of_the_videos_size` |  |  | The home is a temp folder with one screen of the videos size. |
| `test_tour_frames.py` | `test_the_window_fills_the_video` |  |  | The window fills the video. |
| `test_tour_frames.py` | `test_the_music_loops_under_the_picture_and_fades_out` |  |  | The music loops under the picture and fades out. |
| `test_tour_frames.py` | `test_the_sounds_the_voice_and_the_music_each_start_at_their_time` |  |  | The Portal Tour's sound: each cue at its second and volume, the music from the end of the welcome, quiet under the voice and faded out at the end, and a limiter over the sum. |
| `test_tour_frames.py` | `test_without_sound_the_video_is_only_copied` |  |  | Without sound the video is only copied. |
| `test_tour_frames.py` | `test_the_voice_says_a_few_words_as_written_for_it` |  |  | The voice says a few words as written for it. |
| `test_tour_frames.py` | `test_a_frame_goes_to_ffmpeg_without_the_rows_padding` |  |  | A frame goes to ffmpeg without the rows padding. |
| `test_tour_frames.py` | `test_a_crashed_ffmpeg_ends_the_recording_with_a_message` |  |  | A crashed ffmpeg ends the recording with a message. |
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
