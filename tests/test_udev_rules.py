from stadia_controller_linux.core import udev_rules


def rule_lines(text):
    return [line for line in text.splitlines() if line and not line.startswith("#")]


def test_every_rule_gets_uaccess():
    lines = rule_lines(udev_rules.rules_text(uaccess=True))
    assert len(lines) == 6
    assert all(line.endswith('TAG+="uaccess"') for line in lines)


def test_without_logind_rules_fall_back_to_mode():
    assert all('MODE="0666"' in line for line in rule_lines(udev_rules.rules_text(uaccess=False)))


def test_all_four_identities_covered():
    text = udev_rules.rules_text(uaccess=True)
    for needle in ("18d1", "*18D1:9400*", "1fc9", "0135", "15a2", "0073"):
        assert needle in text


def test_manual_commands_mirror_install():
    commands = udev_rules.manual_commands()
    assert udev_rules.RULES_PATH in commands
    assert "udevadm control --reload-rules" in commands
    assert commands.count("EOF") == 2
