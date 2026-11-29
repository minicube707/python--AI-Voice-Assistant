def assert_command_equal(test_case, actual, expected):
    
    test_case.assertEqual(
        actual.intent,
        expected.intent,
        "Intent différent",
    )

    test_case.assertEqual(
        actual.text,
        expected.text,
        "Text différent",
    )

    test_case.assertEqual(
        actual.status,
        expected.status,
        "Status différent",
    )


    if actual.status != 'ok':
        return
    
    test_case.assertEqual(
        actual.argument["replay"],
        expected.argument["replay"],
        "Replay différent",
    )
    
    if actual.argument["replay"]:
        return

    test_case.assertEqual(
        actual.argument["annonce"],
        expected.argument["annonce"],
        "Annonce différente",
    )

    test_case.assertEqual(
        actual.argument["list_song"],
        expected.argument["list_song"],
        "Liste des morceaux différente",
    )