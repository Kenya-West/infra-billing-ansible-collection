======================================
kenyawest.infra\_billing Release Notes
======================================

.. contents:: Topics

v1.0.3
======

Minor Changes
-------------

- records - support the ``1cent`` (1Cent.host) driver of infra-billing 0.73.0.

Breaking Changes / Porting Guide
--------------------------------

- records - driver ``tubehosting`` now needs an API key in ``token`` to create an account, as infra-billing 0.72.0 does. ``username``, ``password`` and ``totp_secret`` are no longer sent.

v1.0.2
======

Minor Changes
-------------

- records - support the infra-billing 0.70.0 drivers ruvds, akenai, googlecloud, cloudru, vkcloud, ultahost, h2nexus, senko, gigahost and serverspace.

Bugfixes
--------

- records - stop sending ``api_url`` to drivers that do not store it, which planned an update on every run.

v1.0.1
======

Bugfixes
--------

- infra_billing role - add the README that Ansible Galaxy requires to import the collection.

v1.0.0
======

Release Summary
---------------

Initial release. Follows the infra-billing 0.60.0 API.

New Modules
-----------

- kenyawest.infra_billing.pull - Pull billing data into existing host\_vars files.
- kenyawest.infra_billing.records - Read or reconcile infra\-billing records.
