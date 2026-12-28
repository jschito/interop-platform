import type { TermsMessages } from './terms.de'

/**
 * Terms of use — the English courtesy translation of terms.de.ts. The German
 * version prevails (clause 13.4); the page says so at the top. Keep the clause
 * numbers identical to the German file: other documents refer to them.
 */
export const termsEn: TermsMessages = {
  navLabel: 'Terms of use',
  title: 'Terms of use',
  subtitle: 'Version of 28 December 2026 · applies to {host}',
  updated: 'Last updated: 28 December 2026',
  translationNote:
    'This is a courtesy translation. In case of any discrepancy, the German version prevails — ' +
    'switch the language to German (DE) to read the authoritative text.',
  backToApp: 'Back to the application',
  backToLogin: 'To the sign-in page',
  privacyLink: 'Privacy policy',
  imprintLink: 'Imprint',
  accept: {
    before: 'I have read the ',
    link: 'terms of use',
    after: ' and agree to them.',
  },
  gate: {
    title: 'Terms of use',
    intro:
      'This platform has terms of use, in the version of 28 December 2026. Please read them and ' +
      'confirm that you agree — then you can carry on.',
    summaryTitle: 'The essentials',
    summary: [
      'The platform is a practice environment. Confidential data and sensitive personal data do ' +
        'not belong in it.',
      'It is provided without warranty. The operator is liable only for intent and gross ' +
        'negligence — not for loss of data and not for the results of the tools.',
      'Access is personal and ends after the course. Save what you want to keep yourself.',
      'What you do with the platform, what you upload and what you do with the results is ' +
        'your own responsibility.',
    ],
    readFull: 'Read the full terms of use',
    confirm: 'Agree and continue',
    logout: 'Sign out',
    failed: 'Your agreement could not be saved. Please try again.',
  },
  sections: [
    {
      no: '1',
      title: 'Scope',
      clauses: [
        {
          no: '1.1',
          text:
            'These terms of use govern the use of the learning platform {host} ' +
            'with all its functions (the "platform"): the account, the personal database access, ' +
            'the tools for conversion, import, validation and transformation, the data views and ' +
            'the MCP access. The operator is {operator} (the "operator"); the full details are ' +
            'given in the imprint.',
        },
        {
          no: '1.2',
          text:
            'They apply to every person who has an account on the platform (the "users"), ' +
            'whether the access exists as part of a university course or of a course run by the ' +
            'operator.',
        },
        {
          no: '1.3',
          text:
            'By registering, or by confirming these terms of use on the platform, users agree to ' +
            'them. The platform cannot be used without this agreement.',
        },
        {
          no: '1.4',
          text:
            "For courses run by the operator, the operator's General Terms and Conditions for " +
            'Courses and Workshops and the course contract apply in addition; for the use of the ' +
            'platform, these terms of use take precedence. For university courses, the ' +
            "university's regulations remain reserved; the relationship between the users and " +
            'the university is not the subject of these terms of use.',
        },
      ],
    },
    {
      no: '2',
      title: 'Account and access',
      clauses: [
        {
          no: '2.1',
          text:
            'An account can only be opened with the course code and the enrolment key of a ' +
            'university course or a course. There is no entitlement to an account or to a seat.',
        },
        {
          no: '2.2',
          text:
            'The account, the database access and MCP tokens are personal. Users keep their ' +
            'credentials secret, do not pass them on, and tell the operator without delay if ' +
            'they suspect misuse. Whatever happens through an account is attributed to the ' +
            'person it belongs to.',
        },
        {
          no: '2.3',
          text:
            'The seat and the database access end at the end of the course plus the grace ' +
            'period; the platform shows the date with the seat. When the course is deleted, its ' +
            'database schemas and their contents are removed irrevocably. Uploaded files and the ' +
            'results of jobs are deleted after the period stated in the privacy policy.',
        },
        {
          no: '2.4',
          text: 'Users can delete their account at any time under "Account".',
        },
      ],
    },
    {
      no: '3',
      title: 'Purpose of the platform',
      clauses: [
        {
          no: '3.1',
          text:
            'The platform is a teaching and practice environment. It is not intended for ' +
            'productive use and replaces neither a specialist system nor a data store or an ' +
            'archive.',
        },
        {
          no: '3.2',
          text:
            'Only data needed for practising belongs on the platform. Confidential or secret ' +
            'data, sensitive personal data, and data the user has no right to use must neither ' +
            'be uploaded nor written to the database.',
        },
        {
          no: '3.3',
          text:
            'What the tools of the platform deliver — conversions, imports and exports, ' +
            'validation reports, transformations, diagrams, and answers of language models ' +
            'through the MCP access — are practice results. Whoever uses them outside the course ' +
            'checks them first. In particular, a validation report of the platform is not an ' +
            'official check and not evidence towards an authority.',
        },
        {
          no: '3.4',
          text:
            'Users save work they want to keep themselves, and in good time before the seat ends.',
        },
      ],
    },
    {
      no: '4',
      title: 'Permitted use',
      clauses: [
        {
          no: '4.1',
          text:
            'Users use the platform for the university course or the course for which they were ' +
            'given access, and for their own learning.',
        },
        {
          no: '4.2',
          text: 'It is forbidden, in particular,',
          items: [
            'to access the data, schemas or accounts of others, or to attempt to;',
            'to circumvent security measures and technical limits (connection and time limits, ' +
              'storage limits, restrictions on queries);',
            'to put an excessive load on the platform, in particular by automated mass queries, ' +
              'or to run services for third parties through it;',
            'to upload or distribute unlawful content or malware;',
            'to use the forwarding of queries to third-party services (clause 6.2) for mass ' +
              'queries or for attacks on those services;',
            'to hand the access to third parties or to exploit it commercially.',
          ],
        },
        {
          no: '4.3',
          text:
            'Whoever finds a security vulnerability reports it to the operator and does not ' +
            'exploit it.',
        },
      ],
    },
    {
      no: '5',
      title: 'User content',
      clauses: [
        {
          no: '5.1',
          text:
            'The rights to the data that users upload or create remain with them or with the ' +
            'respective rights holders. The operator stores and processes this data only as far ' +
            'as is needed to run the platform and to hold the course.',
        },
        {
          no: '5.2',
          text:
            'Users are responsible for being allowed to use their data on the platform. If third ' +
            'parties raise claims against the operator because of such data, the users indemnify ' +
            'the operator.',
        },
        {
          no: '5.3',
          text:
            'As the administrator of the database, the operator can see the contents of the ' +
            'practice schemas. The operator does so only as far as is needed for operation, ' +
            'troubleshooting and support in the course.',
        },
        {
          no: '5.4',
          text:
            'The operator may remove content that violates these terms of use or the law.',
        },
      ],
    },
    {
      no: '6',
      title: 'Third-party data, services and material',
      clauses: [
        {
          no: '6.1',
          text:
            'The practice data (in particular the federal inventories ISOS and KGS) and the ' +
            'INTERLIS models are subject to the terms of use of the bodies that publish them.',
        },
        {
          no: '6.2',
          text:
            "At the users' instruction, the platform queries public third-party services (e.g. " +
            'geoservices of the Confederation and the cantons, OpenStreetMap, Wikidata, model ' +
            'repositories). Their terms of use apply to these services. The operator is not ' +
            'liable for their availability, their content or for changes to them.',
        },
        {
          no: '6.3',
          text:
            'Exercises, example models, example data and sample solutions of a course (the ' +
            '"course material") are protected by copyright. Users may use them for their own ' +
            'learning. Passing them on and publishing them is only allowed where the course ' +
            'material is under a licence that permits it, or where the rights holder agrees.',
        },
        {
          no: '6.4',
          text:
            'The source code of the platform is under the MIT licence. These terms of use apply ' +
            'to the platform run by the operator, not to copies that others run themselves with ' +
            'the source code.',
        },
      ],
    },
    {
      no: '7',
      title: 'MCP access and language models',
      clauses: [
        {
          no: '7.1',
          text:
            'Through the MCP access, users can connect a chat program or a language model to the ' +
            'tools of the platform. The token for this is personal (clause 2.2).',
        },
        {
          no: '7.2',
          text:
            'Whoever connects a program or a service of a third party sends it the queries and ' +
            "their results. That third party's terms apply; the responsibility lies with the " +
            'users.',
        },
        {
          no: '7.3',
          text:
            'Answers of language models can be wrong or incomplete. The operator gives no ' +
            'warranty for them.',
        },
      ],
    },
    {
      no: '8',
      title: 'Availability and changes to the platform',
      clauses: [
        {
          no: '8.1',
          text:
            'The operator does not promise any particular availability. The platform can be ' +
            'interrupted at any time for maintenance, because of faults or for security reasons; ' +
            'data can be lost in the process. These terms of use give no entitlement to support.',
        },
        {
          no: '8.2',
          text:
            'The operator can change, restrict or discontinue functions. If the operator ' +
            'discontinues the platform, this is announced, where possible, early enough for ' +
            'users to save their work.',
        },
      ],
    },
    {
      no: '9',
      title: 'Blocking',
      clauses: [
        {
          no: '9.1',
          text:
            'If users violate these terms of use, or if there is a well-founded suspicion that ' +
            'they do, the operator can block the access temporarily or permanently without prior ' +
            'notice and remove the content concerned.',
        },
        {
          no: '9.2',
          text: 'Claims under a course contract with the operator are governed by that contract.',
        },
      ],
    },
    {
      no: '10',
      title: 'Warranty and liability',
      clauses: [
        {
          no: '10.1',
          text:
            'The platform is provided "as is". The operator gives no warranty for correctness, ' +
            'completeness, fitness for a particular purpose or uninterrupted availability.',
        },
        {
          no: '10.2',
          text:
            'The operator is liable solely for damage it causes intentionally or through gross ' +
            'negligence. Any further liability, in particular for slight negligence and for ' +
            'auxiliary persons, is excluded. This exclusion does not apply to personal injury.',
        },
        {
          no: '10.3',
          text:
            'Excluded to the same extent is, in particular, liability for the loss of or damage ' +
            'to data, for the results of the tools of the platform and their use, for ' +
            'interruptions and the discontinuation of the platform, for third-party services, ' +
            'and for indirect and consequential damage such as lost profit.',
        },
        {
          no: '10.4',
          text:
            'Where the access exists as part of a course run by the operator, the limitation of ' +
            "liability in the operator's General Terms and Conditions for Courses and Workshops " +
            'applies in addition.',
        },
        {
          no: '10.5',
          text:
            'Users are liable to the operator for damage they culpably cause by violating these ' +
            'terms of use.',
        },
        {
          no: '10.6',
          text:
            'Users use the platform on their own responsibility. They alone are responsible for ' +
            'what they do with the platform, for the content they upload, create or pass on, ' +
            'and for the use of results outside the platform. The operator does not check this ' +
            'content or these results; its liability for them is excluded to the extent of ' +
            'clause 10.2.',
        },
        {
          no: '10.7',
          text:
            'If third parties assert claims against the operator that arise from the use of the ' +
            'platform by users — in particular because of their content, because of a violation ' +
            'of these terms of use or of the law, or because of the use of results — the users ' +
            'concerned shall indemnify the operator against these claims and reimburse the ' +
            'reasonable costs of legal defence.',
        },
      ],
    },
    {
      no: '11',
      title: 'Data protection',
      clauses: [
        {
          no: '11.1',
          text:
            "How the operator processes personal data is described in the platform's privacy " +
            'policy. It can be reached from every page through the link "Privacy".',
        },
      ],
    },
    {
      no: '12',
      title: 'Changes to these terms of use',
      clauses: [
        {
          no: '12.1',
          text:
            'The operator can amend these terms of use. The platform puts substantial changes to ' +
            'the users for their agreement at their next sign-in. Whoever does not agree cannot ' +
            'continue to use the platform and can delete their account.',
        },
      ],
    },
    {
      no: '13',
      title: 'Final provisions',
      clauses: [
        {
          no: '13.1',
          text:
            'Should a provision of these terms of use be invalid, the validity of the remaining ' +
            'provisions is not affected.',
        },
        {
          no: '13.2',
          text: 'Swiss law applies.',
        },
        {
          no: '13.3',
          text: 'The place of jurisdiction is {seat}.',
        },
        {
          no: '13.4',
          text: 'The German version of these terms of use is authoritative.',
        },
      ],
    },
  ],
}
