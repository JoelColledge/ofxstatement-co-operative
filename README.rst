~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Co-operative Bank (UK) plugin for ofxstatement
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This plugin for `ofxstatement`_ converts CSV statements downloaded from
The Co-operative Bank (UK) online banking into OFX, suitable for importing
into GnuCash, Beancount and similar tools.

.. _ofxstatement: https://github.com/kedder/ofxstatement


Input format
============

The plugin expects CSV files as exported by Co-operative Bank online banking,
with the following columns and a header row::

  "Date","Description","Type","Money In","Money Out","Balance"

Dates are ``YYYY-MM-DD``. Each row has either ``Money In`` or ``Money Out``
populated; ``Balance`` is the balance *after* the transaction.

If the downloaded filename has the form ``<sortcode>_<account>_<date>.csv``
(e.g. ``089273_88358295_2026-05-15.csv``), the sort code and account number
are picked up automatically and written to the resulting OFX.


Installation
============

::

  pip install ofxstatement-co-operative

Or, from a checkout::

  pip install -e .

Check the plugin is registered::

  $ ofxstatement list-plugins
  The following plugins are available:

    co_operative     Co-operative Bank (UK) CSV plugin


Usage
=====

::

  ofxstatement convert -t co_operative statement.csv statement.ofx


Configuration
=============

Defaults can be overridden via ``~/.config/ofxstatement/config.ini``::

  [co-op]
  plugin = co_operative
  bank_id = 089273
  account_id = 88358295
  currency = GBP

Then::

  ofxstatement convert -t co-op statement.csv statement.ofx


Transaction type mapping
========================

============  ==============
CSV ``Type``  OFX ``TRNTYPE``
============  ==============
DD            DIRECTDEBIT
TRANSFER      XFER
PURCHASE      POS
STO           REPEATPMT
BP            PAYMENT
CHQ           CHECK
ATM           ATM
FEE           FEE
INT           INT
CREDIT        CREDIT
DEBIT         DEBIT
============  ==============

Unknown values fall back to ``CREDIT`` or ``DEBIT`` based on amount sign.


License
=======

MIT — see ``LICENSE``.
