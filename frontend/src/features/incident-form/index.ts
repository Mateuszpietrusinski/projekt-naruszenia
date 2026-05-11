/**
 * Public barrel for the `incident-form` feature.
 *
 * Only the top-level page component is re-exported here. Sibling files
 * (components, hooks, schemas, api) are private to the feature and must
 * NOT be imported by other features — `eslint-plugin-import`'s
 * `no-restricted-paths` rule enforces this in CI.
 */
export { IncidentFormPage } from "./IncidentFormPage";
