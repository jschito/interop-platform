"""UMLT — the semantic transformation of the MDDTWR (element E).

A reimplementation of the mechanism of the mdWFS project (ETH Zurich / TU Munich,
2006–2011): mapping rules between two INTERLIS models are written in UMLT and
executed against data in the standard transfer format.

No code of the original prototype is public, so this package is built from the
published specification:

  * the UMLT HUTN grammar — Staub (2009), ch. 5.3.3; Fichtinger (2011), app. C
  * the UMLT metamodel — Staub (2009), fig. 5.7; Donaubauer et al. (2010)
  * the function catalogue — Fichtinger (2011), table 12 and app. C
  * identifiers and associations — Staub (2009), ch. 5.4.3

Modules:

  model      the two conceptual models, read from what ili2c compiled (IlisMeta16)
  syntax     UMLT HUTN text  <->  syntax tree
  check      a mapping against its two models, without touching data
  functions  the function catalogue
  store      the working store ili2db derives from a model (GeoPackage)
  engine     executes a mapping: source store -> target store
  xmi        the third representation of a mapping, the one a service exchanges
  wfs        the ordinary WFS that serves a transformation result

Everything here is pure Python on files; nothing needs the application database,
which is why the whole package is unit-tested without one.
"""
