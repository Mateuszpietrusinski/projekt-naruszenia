Feature: BDD layer smoke check
  Confirms pytest-bdd is wired correctly. Real scenarios from OpenSpec
  changes will replace this stub once the first slice lands.

  @smoke
  Scenario: The BDD layer can execute a minimal Given/When/Then
    Given an empty list of incidents
    When a single incident is appended
    Then the list contains exactly one incident
