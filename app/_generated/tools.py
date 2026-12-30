"""Auto-generated MCP tool registry. Do not edit by hand.

Run `./.venv/bin/python scripts/regen.py` after the upstream OpenAPI spec
changes.
"""
from __future__ import annotations

import json
from typing import Any, Final


Tool = dict[str, Any]


_TOOLS_JSON = r"""[
    {
        "name": "activateWorkflow",
        "description": "Activate a workflow. Turn the published workflow on, so real events run it. Use it to resume a workflow you paused with `deactivateWorkflow`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/activate",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Turn workflow on",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "addBulkCallContact",
        "description": "Add contact to dynamic campaign. Push one contact into a dynamic bulk-call campaign.\n\nDynamic campaigns are created from the dashboard (Bulk Call > Create New\nCampaign > Dynamic Campaign) and wait for contacts. Use this webhook to feed\nthem from a CRM, form or automation platform. The contact is queued at once.\nThe campaign calls it as soon as it is within operating hours.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {
                    "type": "integer",
                    "description": "ID of the dynamic campaign to add the contact to."
                },
                "to_number": {
                    "description": "Contact phone number in international format (e.g., +15551234567).",
                    "example": "+15551234567",
                    "type": "string"
                },
                "custom_variables": {
                    "additionalProperties": true,
                    "description": "Key-value pairs passed to the agent as context for this\ncall, so the agent can reference them during the\nconversation (e.g. the contact's name or reason for the\ncall). Match these keys to the variables used in your\nagent's welcome message or prompt.\n",
                    "example": {
                        "interest": "Home Insurance",
                        "name": "Demo User"
                    },
                    "type": "object"
                },
                "metadata": {
                    "additionalProperties": true,
                    "description": "Key-value pairs stored on the contact for your own\ntracking (e.g. CRM or lead IDs). Not shared with the\nagent.\n",
                    "example": {
                        "crm_lead_id": "lead_9876",
                        "source": "website_form"
                    },
                    "type": "object"
                },
                "previous_from_number": {
                    "description": "The number that called this person last. With\n`call_back_from_different_number` on, the call goes out\nfrom another number in the pool.\n",
                    "example": "+15557654321",
                    "type": "string"
                }
            },
            "required": [
                "campaign_id",
                "to_number"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/bulk_call/{campaign_id}/add_contact",
        "path_params": [
            "campaign_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Add contact to campaign",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "addBulkCallContacts",
        "description": "Add contacts in bulk. Add up to 1000 contacts to a campaign in one request.\n\nThis is the batch form of Add contact to dynamic campaign. Prefer it\nwhenever you have more than a handful of contacts.\n\nRepeated numbers are kept, not merged. The same number with different\nvariables is called twice.\n\nRows that fail validation are reported in `rejected`, and the rest are still\nadded. A row missing a column that the campaign's `call_conditions` need is\nalso rejected. The condition values are not evaluated on this route.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "contacts": {
                    "description": "Each row needs `to_number`. Note this differs from the\n`contact_list` on Create bulk call, which uses\n`phone_number` and takes loose keys: here the variables go\nin an explicit `custom_variables` object.\n",
                    "items": {
                        "properties": {
                            "to_number": {
                                "description": "Number to call, in international format.",
                                "example": "+15551234567",
                                "type": "string"
                            },
                            "custom_variables": {
                                "additionalProperties": true,
                                "description": "Passed to the agent as context for this call, so it\ncan use them in the conversation.\n",
                                "example": {
                                    "contact_name": "Ravi"
                                },
                                "type": "object"
                            },
                            "metadata": {
                                "additionalProperties": true,
                                "description": "Stored with the contact and returned on its row in\nBulk call results. Not shown to the agent.\n",
                                "type": "object"
                            },
                            "previous_from_number": {
                                "description": "The number that called this person last. With\n`call_back_from_different_number` on, the call goes\nout from another number in the pool.\n",
                                "example": "+15557654321",
                                "type": "string"
                            }
                        },
                        "required": [
                            "to_number"
                        ],
                        "type": "object"
                    },
                    "maxItems": 1000,
                    "type": "array"
                }
            },
            "required": [
                "campaign_id",
                "contacts"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/bulk_call/{campaign_id}/add_contacts",
        "path_params": [
            "campaign_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Add contacts to campaign in bulk",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "addBulkCallNumber",
        "description": "Add number to rotation pool. Add one of your numbers to the campaign's rotation pool.\n\nIt works while the campaign runs, so use it to bring in a fresh number when\nhealthy ones run low.\n\nThe number must be yours and not already in the pool. It may have any agent\nof its own: the campaign's agent makes the calls, and the number's agent\nstill answers people who call it back. A number with no agent at all gets\nthis campaign's agent attached as its inbound agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "phone_number_id": {
                    "description": "One of your numbers, from List phone numbers.",
                    "example": 178,
                    "type": "integer"
                }
            },
            "required": [
                "bulk_call_id",
                "phone_number_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/bulk_call/{bulk_call_id}/numbers",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Add number to rotation pool",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "addCaseMessage",
        "description": "Add case message. Post a message on the customer's support case, as the customer. Reopens a resolved case.",
        "input_schema": {
            "type": "object",
            "properties": {
                "case_number": {
                    "type": "string",
                    "description": "The case number."
                },
                "body": {
                    "type": "string",
                    "maxLength": 10000
                }
            },
            "required": [
                "body",
                "case_number"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/support/cases/{case_number}/messages",
        "path_params": [
            "case_number"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Add case message",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "operator_only": true
    },
    {
        "name": "addPostCallAction",
        "description": "Add a post-call action. Add one post-call action to an agent.\n\nThe agent's other actions stay as they are. Send an `Idempotency-Key` header\nto retry safely: the same key and body return the action the first request\nadded.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "Idempotency-Key": {
                    "type": "string",
                    "description": "Any unique string. A retry with the same key and body adds nothing new."
                },
                "type": {
                    "description": "The channel. It cannot change after the action is created:\ndelete it and add a new one. `google_sheets`, `slack`,\n`salesforce`, `hubspot` and `zoho_bigin` deliver through an\naccount connected in the dashboard: pass its id as\n`integration_id` (see List integrations).\n",
                    "enum": [
                        "email",
                        "webhook",
                        "omni_crm",
                        "cloud_whatsapp",
                        "workflow",
                        "google_sheets",
                        "slack",
                        "salesforce",
                        "hubspot",
                        "zoho_bigin"
                    ],
                    "type": "string"
                },
                "integration_id": {
                    "description": "`google_sheets`, `slack`, `salesforce`, `hubspot`, `zoho_bigin`\nonly, required: the id of your integration of that type.\n",
                    "type": "integer"
                },
                "spreadsheet_id": {
                    "description": "`google_sheets` only, required: the id in the sheet's URL, the\npart after `/d/`.\n",
                    "example": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms",
                    "type": "string"
                },
                "spreadsheet_name": {
                    "description": "`google_sheets` only: the sheet's name, for display.",
                    "type": "string"
                },
                "worksheet_name": {
                    "description": "`google_sheets` only: the tab to append to. Defaults to `Sheet1`.",
                    "example": "Calls",
                    "type": "string"
                },
                "channel_id": {
                    "description": "`slack` only: the channel id. Send this or `channel_name`.",
                    "example": "C08RTQ1NY81",
                    "type": "string"
                },
                "channel_name": {
                    "description": "`slack` only: the channel name. Send this or `channel_id`.",
                    "example": "sales",
                    "type": "string"
                },
                "object_name": {
                    "description": "`salesforce`: `Lead` (default), `Contact`, `Account`,\n`Opportunity`, `Case`, `Task` or `Product`. `hubspot`, required:\n`contact`, `company`, `deal` or `ticket`. Both send a fixed set of\nfields for the chosen object, so they take no `extracted_variables`.\n",
                    "type": "string"
                },
                "create_call_log": {
                    "description": "`zoho_bigin` only: log the call in Zoho Bigin. Defaults to true.",
                    "type": "boolean"
                },
                "update_contact": {
                    "description": "`zoho_bigin` only: update a matching contact with what the call captured. Defaults to true.",
                    "type": "boolean"
                },
                "create_contact": {
                    "description": "`zoho_bigin` only: create a contact when no contact matches. Defaults to true.",
                    "type": "boolean"
                },
                "action": {
                    "description": "`salesforce` only: `upsert` finds the record by the caller's number\nand updates it or creates it. `create` creates a new record every\ncall. Defaults to `create`.\n",
                    "enum": [
                        "create",
                        "upsert"
                    ],
                    "type": "string"
                },
                "match_field": {
                    "description": "`salesforce` only, with `upsert`: the phone field the caller's number is looked up in. Defaults to `Phone`.",
                    "example": "Phone",
                    "type": "string"
                },
                "log_call": {
                    "description": "`salesforce` only: log the call on the record, with the summary and recording link. Defaults to false.",
                    "type": "boolean"
                },
                "add_note": {
                    "description": "`salesforce` only: add the call summary as a note on the record. Defaults to false.",
                    "type": "boolean"
                },
                "recipients": {
                    "description": "`email` only, required: the addresses to notify.",
                    "example": [
                        "support@acme-corp.io"
                    ],
                    "items": {
                        "format": "email",
                        "type": "string"
                    },
                    "type": "array"
                },
                "url": {
                    "description": "`webhook` only, required: the endpoint that receives a POST with the call payload.",
                    "example": "https://crm.acme-corp.io/omnidim-callback",
                    "format": "uri",
                    "type": "string"
                },
                "phone_number_id": {
                    "description": "`cloud_whatsapp` only, required: your Cloud WhatsApp number the message is sent from. Also send `template_id` or `templates`, or nothing is sent.",
                    "type": "integer"
                },
                "template_id": {
                    "description": "`cloud_whatsapp` only: an approved template on that number.",
                    "type": "integer"
                },
                "template_variables": {
                    "description": "`cloud_whatsapp` only: which extracted variable fills each template placeholder.",
                    "items": {
                        "properties": {
                            "index": {
                                "description": "The placeholder number, as a string.",
                                "example": "1",
                                "type": "string"
                            },
                            "extracted_var": {
                                "description": "The key of the extracted variable whose value fills this placeholder.",
                                "example": "customer_name",
                                "type": "string"
                            }
                        },
                        "type": "object"
                    },
                    "type": "array"
                },
                "templates": {
                    "description": "`cloud_whatsapp` only: one or more templates to send.",
                    "items": {
                        "description": "One Cloud WhatsApp template to send after the call.",
                        "properties": {
                            "template_id": {
                                "description": "An approved template on the chosen number.",
                                "type": "integer"
                            },
                            "usage_description": {
                                "description": "When this template should be sent. After the call, the model reads\nthese descriptions to choose which templates fit the conversation.\n",
                                "example": "Send when the caller books an appointment.",
                                "type": "string"
                            },
                            "always_send": {
                                "description": "Send this template after every call, whichever templates the model chooses.",
                                "type": "boolean"
                            },
                            "variable_mappings": {
                                "description": "How to fill each template placeholder.",
                                "items": {
                                    "properties": {
                                        "index": {
                                            "description": "The placeholder number, as a string.",
                                            "example": "1",
                                            "type": "string"
                                        },
                                        "extracted_var": {
                                            "description": "The extracted variable whose value fills this placeholder.",
                                            "type": "string"
                                        },
                                        "static_value": {
                                            "description": "A fixed value for this placeholder. When set, it is used\ninstead of the extracted variable.\n",
                                            "type": "string"
                                        },
                                        "mode": {
                                            "description": "Which input the dashboard shows for this placeholder. It\ndoes not change the value sent: a `static_value` is used\nfirst, then the extracted variable, then `fallback_value`.\n",
                                            "enum": [
                                                "variable",
                                                "static"
                                            ],
                                            "type": "string"
                                        },
                                        "fallback_value": {
                                            "description": "The value to use when the variable is not extracted.",
                                            "type": "string"
                                        }
                                    },
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "type": "object"
                    },
                    "type": "array"
                },
                "workflow_id": {
                    "description": "`workflow` only, required: the workflow to run. It must have a published version, or the action is skipped.",
                    "type": "integer"
                },
                "include": {
                    "description": "Which sections to include.",
                    "items": {
                        "enum": [
                            "summary",
                            "extracted_variables",
                            "fullConversation",
                            "sentiment"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                },
                "extracted_variables": {
                    "description": "Variables the model should pull out of the conversation. A key\nalready used by another action on this agent must have the same\nprompt, or the request is refused with `400`. Other actions are\nnever changed to match.\n",
                    "items": {
                        "properties": {
                            "key": {
                                "description": "Unique identifier for the variable in the post-call payload.",
                                "example": "customer_issue",
                                "type": "string"
                            },
                            "prompt": {
                                "description": "Instruction for the model on what to pull out of the conversation.",
                                "example": "Identify the main issue the customer is experiencing.",
                                "type": "string"
                            }
                        },
                        "required": [
                            "key",
                            "prompt"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "trigger_call_statuses": {
                    "description": "Call outcomes that fire this action. Omit to use the default\n(`completed`, `voicemail_detected`).\n",
                    "items": {
                        "enum": [
                            "completed",
                            "voicemail_detected",
                            "failed",
                            "no-answer",
                            "busy",
                            "canceled"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                }
            },
            "required": [
                "agent_id",
                "type"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/agents/{agent_id}/post-call-actions",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [
            "Idempotency-Key"
        ],
        "annotations": {
            "title": "Add a post-call action",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "addWhatsappCampaignContacts",
        "description": "Add campaign contacts. Add one contact, or up to 500 at once, to a campaign.\n\nOn a draft they are stored for launch. On a running campaign they are sent\nnow. A contact already in the campaign is skipped, so a retry is safe.\n\nEach contact needs a `phone_number`. Every other key is kept and can fill a\ntemplate parameter through `variable_mapping`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp campaign, from `listWhatsappCampaigns`."
                },
                "items": {
                    "type": "array",
                    "items": {
                        "additionalProperties": true,
                        "description": "One contact. `phone_number` is required. Any other key is kept on the\ncontact and can fill a template parameter through `variable_mapping`.\n",
                        "properties": {
                            "phone_number": {
                                "description": "The customer's number in international format, such as `+15551234567`.",
                                "type": "string"
                            },
                            "contact_name": {
                                "description": "A name for your team. `name` works too.",
                                "type": "string"
                            }
                        },
                        "required": [
                            "phone_number"
                        ],
                        "type": "object"
                    },
                    "maxItems": 500,
                    "description": "Send a list, even for one item. It becomes the request body."
                }
            },
            "required": [
                "campaign_id",
                "items"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/campaigns/{campaign_id}/contacts",
        "path_params": [
            "campaign_id"
        ],
        "query_params": [],
        "header_params": [],
        "body_list_arg": "items",
        "annotations": {
            "title": "Add contacts to WhatsApp campaign",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "addWhatsappOptOut",
        "description": "Block a customer. Block a customer from receiving messages you start from this number.\n\nThe block lasts until you lift it. The response is `201` for a new block. It\nis `200` with the entry unchanged if the customer was already blocked.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "customer": {
                    "description": "The customer's number in international format, such as `+15551234567`.",
                    "type": "string"
                },
                "note": {
                    "description": "A note for your team.",
                    "maxLength": 500,
                    "type": "string"
                }
            },
            "required": [
                "customer",
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/numbers/{number_id}/opt_outs",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Add WhatsApp opt-out",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "agentIntegrationActions",
        "description": "Attach an integration to an agent, detach it, or edit a custom API integration.\n\nSet `action` to pick what to do.\n\n`update_custom_api`: Edit a custom API integration. Change a custom API integration. Only the fields you send change; agents it\nis attached to use the new settings on their next call. Header values come\nback hidden as `********` from listings: send the real value or leave\n`headers` out. Only the person who created the integration can edit it.\n\n`attach`: Attach an integration to an agent. Attach an integration to an agent.\n\nThe agent can use it on its next call. Integrations already attached stay as\nthey are.\n\n`detach`: Detach an integration from an agent. Remove the integration from the agent. The integration itself is kept and stays available to attach again.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "update_custom_api",
                        "attach",
                        "detach"
                    ],
                    "description": "What to do: update_custom_api, attach, detach."
                },
                "integration_id": {
                    "type": "integer",
                    "description": "The ID of the custom API integration."
                },
                "name": {
                    "description": "Only for `update_custom_api`. A name for the integration.",
                    "type": "string"
                },
                "description": {
                    "description": "Only for `update_custom_api`. What the endpoint does. The agent reads this to decide when to call it.",
                    "type": "string"
                },
                "url": {
                    "format": "uri",
                    "type": "string",
                    "description": "Only for `update_custom_api`."
                },
                "method": {
                    "enum": [
                        "GET",
                        "POST",
                        "PUT",
                        "PATCH",
                        "DELETE"
                    ],
                    "type": "string",
                    "description": "Only for `update_custom_api`."
                },
                "query_params": {
                    "description": "Only for `update_custom_api`. Query string parameters. Replaces the whole list.",
                    "items": {
                        "description": "One query or body parameter of a custom API. With `isLLMGenerated`\ntrue the agent fills the value from the conversation, guided by\n`description`. With it false, the text in `description` is sent as a\nfixed value.\n",
                        "properties": {
                            "key": {
                                "description": "The parameter name your endpoint expects.",
                                "type": "string"
                            },
                            "description": {
                                "description": "What the agent should put here, or the fixed value when `isLLMGenerated` is false.",
                                "type": "string"
                            },
                            "type": {
                                "default": "string",
                                "enum": [
                                    "string",
                                    "number",
                                    "boolean",
                                    "object",
                                    "array"
                                ],
                                "type": "string"
                            },
                            "required": {
                                "description": "Whether the agent must supply this parameter.",
                                "type": "boolean"
                            },
                            "isLLMGenerated": {
                                "default": true,
                                "description": "Let the agent fill this value from the conversation.",
                                "type": "boolean"
                            },
                            "children": {
                                "description": "Nested fields of an `object` or `array` body parameter. Query parameters have no children.",
                                "items": {
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "required": [
                            "key"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "body_params": {
                    "description": "Only for `update_custom_api`. Request body fields, sent as JSON. Replaces the whole list.",
                    "items": {
                        "description": "One query or body parameter of a custom API. With `isLLMGenerated`\ntrue the agent fills the value from the conversation, guided by\n`description`. With it false, the text in `description` is sent as a\nfixed value.\n",
                        "properties": {
                            "key": {
                                "description": "The parameter name your endpoint expects.",
                                "type": "string"
                            },
                            "description": {
                                "description": "What the agent should put here, or the fixed value when `isLLMGenerated` is false.",
                                "type": "string"
                            },
                            "type": {
                                "default": "string",
                                "enum": [
                                    "string",
                                    "number",
                                    "boolean",
                                    "object",
                                    "array"
                                ],
                                "type": "string"
                            },
                            "required": {
                                "description": "Whether the agent must supply this parameter.",
                                "type": "boolean"
                            },
                            "isLLMGenerated": {
                                "default": true,
                                "description": "Let the agent fill this value from the conversation.",
                                "type": "boolean"
                            },
                            "children": {
                                "description": "Nested fields of an `object` or `array` body parameter. Query parameters have no children.",
                                "items": {
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "required": [
                            "key"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "request_timeout": {
                    "description": "Only for `update_custom_api`. Seconds to wait for your endpoint before the agent moves on.",
                    "minimum": 1,
                    "type": "integer"
                },
                "agent_id": {
                    "type": "integer",
                    "description": "Only for `attach`, `detach`. The ID of the agent."
                }
            },
            "required": [
                "action",
                "integration_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Attach, detach or edit integration",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        },
        "field": "action",
        "actions": {
            "update_custom_api": {
                "operation": "updateCustomApiIntegration",
                "method": "PATCH",
                "path": "/integrations/custom-api/{integration_id}",
                "path_params": [
                    "integration_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "integration_id",
                    "name",
                    "description",
                    "url",
                    "method",
                    "query_params",
                    "body_params",
                    "request_timeout"
                ],
                "required": [
                    "integration_id"
                ],
                "sends_field": false
            },
            "attach": {
                "operation": "attachAgentIntegration",
                "method": "POST",
                "path": "/agents/{agent_id}/integrations",
                "path_params": [
                    "agent_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "integration_id"
                ],
                "required": [
                    "agent_id",
                    "integration_id"
                ],
                "sends_field": false
            },
            "detach": {
                "operation": "detachAgentIntegration",
                "method": "DELETE",
                "path": "/agents/{agent_id}/integrations/{integration_id}",
                "path_params": [
                    "agent_id",
                    "integration_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "integration_id"
                ],
                "required": [
                    "agent_id",
                    "integration_id"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "agentKnowledgeBaseActions",
        "description": "Attach knowledge-base files to an agent, or detach them.\n\nSet `action` to pick what to do.\n\n`attach`: Attach files to agent. Attach multiple knowledge-base files to an agent.\n\n`detach`: Detach files from agent. Detach multiple knowledge-base files from an agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "attach",
                        "detach"
                    ],
                    "description": "What to do: attach, detach."
                },
                "file_ids": {
                    "description": "List of knowledge-base file IDs to attach.",
                    "example": [
                        17686
                    ],
                    "items": {
                        "type": "integer"
                    },
                    "minItems": 1,
                    "type": "array"
                },
                "agent_id": {
                    "description": "ID of the agent to attach files to.",
                    "example": 158910,
                    "type": "integer"
                },
                "when_to_use": {
                    "description": "Only for `attach`. Instruction to the agent on when to consult these files.",
                    "example": "Use these documents to answer billing-related questions.",
                    "type": "string"
                }
            },
            "required": [
                "action",
                "agent_id",
                "file_ids"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Attach or detach knowledge base files",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "field": "action",
        "actions": {
            "attach": {
                "operation": "attachKnowledgeBaseFiles",
                "method": "POST",
                "path": "/knowledge_base/attach",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "file_ids",
                    "agent_id",
                    "when_to_use"
                ],
                "required": [
                    "agent_id",
                    "file_ids"
                ],
                "sends_field": false
            },
            "detach": {
                "operation": "detachKnowledgeBaseFiles",
                "method": "POST",
                "path": "/knowledge_base/detach",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "file_ids",
                    "agent_id"
                ],
                "required": [
                    "agent_id",
                    "file_ids"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "agentVersionActions",
        "description": "Publish the agent or one saved version, unpublish it, or rename, delete or restore a saved version.\n\nSet `action` to pick what to do.\n\n`rename`: Rename an agent version. Rename a saved version or edit its note. Version history is immutable otherwise; only the name and note can change.\n\n`delete`: Delete an agent version. Delete a saved version.\n\n`publish_current`: Publish an agent. Publish the agent's current setup. It is saved as a version and callers\nhear exactly that version until the next publish; later edits wait for it.\nNeeds agent versioning on your plan.\n\n`unpublish`: Unpublish an agent. Stop serving a published version. Every edit is live again at once.\n\n`publish`: Publish an agent version. Put one saved version live. Callers hear it until the next publish. Your\nworking draft is not touched.\n\n`restore`: Restore an agent version. Restore a version onto the live agent.\n\nYour current setup is saved first as a backup version, so restoring is\nundoable. Configuration comes back. Knowledge files or integrations deleted\nsince this version was saved can't be re-linked. They are reported in\n`skipped`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "rename",
                        "delete",
                        "publish_current",
                        "unpublish",
                        "publish",
                        "restore"
                    ],
                    "description": "What to do: rename, delete, publish_current, unpublish, publish, restore."
                },
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "version_number": {
                    "type": "integer",
                    "description": "Only for `rename`, `delete`, `publish`, `restore`. The version number, as returned in `version_number` from the list or save endpoints."
                },
                "name": {
                    "description": "Only for `rename`. New display name for the version.",
                    "example": "v2 pricing script",
                    "type": "string"
                },
                "note": {
                    "description": "Only for `rename`. New note for the version.",
                    "example": "Shorter opener, new objection handling.",
                    "type": "string"
                }
            },
            "required": [
                "action",
                "agent_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Publish, restore or manage agent versions",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "field": "action",
        "actions": {
            "rename": {
                "operation": "renameAgentVersion",
                "method": "PATCH",
                "path": "/agents/{agent_id}/versions/{version_number}",
                "path_params": [
                    "agent_id",
                    "version_number"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "version_number",
                    "name",
                    "note"
                ],
                "required": [
                    "agent_id",
                    "version_number"
                ],
                "sends_field": false
            },
            "delete": {
                "operation": "deleteAgentVersion",
                "method": "DELETE",
                "path": "/agents/{agent_id}/versions/{version_number}",
                "path_params": [
                    "agent_id",
                    "version_number"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "version_number"
                ],
                "required": [
                    "agent_id",
                    "version_number"
                ],
                "sends_field": false
            },
            "publish_current": {
                "operation": "publishAgent",
                "method": "POST",
                "path": "/agents/{agent_id}/publish",
                "path_params": [
                    "agent_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id"
                ],
                "required": [
                    "agent_id"
                ],
                "sends_field": false
            },
            "unpublish": {
                "operation": "unpublishAgent",
                "method": "POST",
                "path": "/agents/{agent_id}/unpublish",
                "path_params": [
                    "agent_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id"
                ],
                "required": [
                    "agent_id"
                ],
                "sends_field": false
            },
            "publish": {
                "operation": "publishAgentVersion",
                "method": "POST",
                "path": "/agents/{agent_id}/versions/{version_number}/publish",
                "path_params": [
                    "agent_id",
                    "version_number"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "version_number"
                ],
                "required": [
                    "agent_id",
                    "version_number"
                ],
                "sends_field": false
            },
            "restore": {
                "operation": "restoreAgentVersion",
                "method": "POST",
                "path": "/agents/{agent_id}/versions/{version_number}/restore",
                "path_params": [
                    "agent_id",
                    "version_number"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "agent_id",
                    "version_number"
                ],
                "required": [
                    "agent_id",
                    "version_number"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "bulkCallActions",
        "description": "Start, cancel, pause, resume or reschedule a bulk-call campaign, cancel its scheduled retries, or change its auto retry or report variables.\n\nSet `action` to pick what to do.\n\n`pause`, `resume`, `reschedule`: Bulk call actions. Pause, resume, or reschedule a running campaign.\n\n`cancel`: Cancel bulk call. Cancel a scheduled bulk-call campaign. A campaign that is already running, or is still a draft, is refused.\n\n`start`: Start a draft campaign. Start a campaign that was created with `save_as_draft: true`.\n\nDrafts let you build a campaign over several requests: create it, add\ncontacts in batches, set the number pool, set concurrency, then start\nwhen everything is in place. A campaign that is already running,\nscheduled, or finished cannot be started.\n\n`cancel_retries`: Cancel scheduled retries. Cancel every retry waiting for its scheduled time. Due, queued retries still dial.\n\n`update_auto_retry`: Change a campaign's auto retry. Change auto retry after the campaign was created, with the same rules as\n`createBulkCall`'s `retry_config`. Send `retry_steps`. The deprecated\n`auto_retry_schedule`, `retry_schedule_days` and `retry_schedule_hours`,\nwith `retry_limit`, are still accepted without it. The change is logged\nin the campaign's history.\n\n`set_report_variables`: Set a campaign's report variables. Choose which extracted variables the campaign report counts, as free text\nor as a fixed set of values. Replaces the whole list; send `[]` to clear it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "pause",
                        "resume",
                        "reschedule",
                        "cancel",
                        "start",
                        "cancel_retries",
                        "update_auto_retry",
                        "set_report_variables"
                    ],
                    "description": "What to do: pause, resume, reschedule, cancel, start, cancel_retries, update_auto_retry, set_report_variables."
                },
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "new_scheduled_datetime": {
                    "description": "Only for `pause`, `resume`, `reschedule`. New start time for `reschedule`. Format `YYYY-MM-DD HH:MM:SS`.",
                    "example": "2026-12-25 10:00:00",
                    "type": "string"
                },
                "new_timezone": {
                    "description": "Only for `pause`, `resume`, `reschedule`. IANA timezone for `reschedule`.",
                    "example": "America/New_York",
                    "type": "string"
                },
                "auto_retry": {
                    "description": "Only for `update_auto_retry`. Turn auto retry on or off.",
                    "type": "boolean"
                },
                "retry_limit": {
                    "description": "Only for `update_auto_retry`. How many times to retry a contact. Needed without `retry_steps`.",
                    "maximum": 10,
                    "minimum": 0,
                    "type": "integer"
                },
                "auto_retry_schedule": {
                    "deprecated": true,
                    "description": "Only for `update_auto_retry`. Deprecated: send `retry_steps`. When a retry dials. Needed without `retry_steps`.",
                    "enum": [
                        "immediately",
                        "next_day",
                        "scheduled_time"
                    ],
                    "type": "string"
                },
                "retry_schedule_days": {
                    "deprecated": true,
                    "description": "Only for `update_auto_retry`. Deprecated: send `retry_steps`. With `scheduled_time`, days to wait. Needed without `retry_steps`.",
                    "minimum": 0,
                    "type": "integer"
                },
                "retry_schedule_hours": {
                    "deprecated": true,
                    "description": "Only for `update_auto_retry`. Deprecated: send `retry_steps`. With `scheduled_time`, hours to wait. Needed without `retry_steps`.",
                    "minimum": 0,
                    "type": "integer"
                },
                "retry_steps": {
                    "description": "Only for `update_auto_retry`. One entry per retry, each with its own wait. Replaces `retry_limit` and the schedule.",
                    "items": {
                        "properties": {
                            "delay": {
                                "type": "integer"
                            },
                            "unit": {
                                "enum": [
                                    "minutes",
                                    "hours",
                                    "days"
                                ],
                                "type": "string"
                            },
                            "at": {
                                "description": "Time of day, `HH:MM` (24-hour), on a `days` step only,\nread in `daily_stop_timezone` (the campaign's `timezone`\nwhen `enable_daily_hard_stop` is off). A time that has\nalready passed moves to the next day.\n",
                                "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$",
                                "type": "string"
                            }
                        },
                        "type": "object"
                    },
                    "type": "array"
                },
                "retry_on": {
                    "description": "Only for `update_auto_retry`. Which call outcomes auto retry calls again.",
                    "items": {
                        "enum": [
                            "no-answer",
                            "busy",
                            "failed",
                            "cancelled",
                            "voicemail_detected"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                },
                "retry_unanswered": {
                    "description": "Only for `update_auto_retry`. Which connected calls with no conversation are also retried. `off` retries none.",
                    "enum": [
                        "off",
                        "no_reply",
                        "no_reply_or_short",
                        "model"
                    ],
                    "type": "string"
                },
                "retry_unanswered_max_seconds": {
                    "description": "Only for `update_auto_retry`. Under `no_reply_or_short`, a call this long or shorter (in seconds) counts as unanswered.",
                    "type": "integer"
                },
                "variable_config": {
                    "items": {
                        "properties": {
                            "variable_name": {
                                "description": "The extracted variable's name, as set on the agent.",
                                "type": "string"
                            },
                            "variable_type": {
                                "default": "text",
                                "enum": [
                                    "text",
                                    "enum"
                                ],
                                "type": "string"
                            },
                            "enum_values": {
                                "description": "With `enum`, the values to count.",
                                "items": {
                                    "type": "string"
                                },
                                "type": "array"
                            }
                        },
                        "required": [
                            "variable_name"
                        ],
                        "type": "object"
                    },
                    "type": "array",
                    "description": "Only for `set_report_variables`."
                }
            },
            "required": [
                "action",
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Control bulk campaign",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        },
        "field": "action",
        "actions": {
            "pause": {
                "operation": "bulkCallActions",
                "method": "PUT",
                "path": "/calls/bulk_call/{bulk_call_id}",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id",
                    "new_scheduled_datetime",
                    "new_timezone"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": true
            },
            "resume": {
                "operation": "bulkCallActions",
                "method": "PUT",
                "path": "/calls/bulk_call/{bulk_call_id}",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id",
                    "new_scheduled_datetime",
                    "new_timezone"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": true
            },
            "reschedule": {
                "operation": "bulkCallActions",
                "method": "PUT",
                "path": "/calls/bulk_call/{bulk_call_id}",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id",
                    "new_scheduled_datetime",
                    "new_timezone"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": true
            },
            "cancel": {
                "operation": "cancelBulkCall",
                "method": "DELETE",
                "path": "/calls/bulk_call/{bulk_call_id}",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": false
            },
            "start": {
                "operation": "startBulkCall",
                "method": "POST",
                "path": "/calls/bulk_call/{bulk_call_id}/start",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": false
            },
            "cancel_retries": {
                "operation": "cancelBulkCallRetries",
                "method": "POST",
                "path": "/calls/bulk_call/{bulk_call_id}/cancel_retries",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id"
                ],
                "required": [
                    "bulk_call_id"
                ],
                "sends_field": false
            },
            "update_auto_retry": {
                "operation": "updateBulkCallAutoRetry",
                "method": "PUT",
                "path": "/calls/bulk_call/{bulk_call_id}/auto_retry",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id",
                    "auto_retry",
                    "retry_limit",
                    "auto_retry_schedule",
                    "retry_schedule_days",
                    "retry_schedule_hours",
                    "retry_steps",
                    "retry_on",
                    "retry_unanswered",
                    "retry_unanswered_max_seconds"
                ],
                "required": [
                    "auto_retry",
                    "bulk_call_id"
                ],
                "sends_field": false
            },
            "set_report_variables": {
                "operation": "updateBulkCallReportVariables",
                "method": "PUT",
                "path": "/calls/bulk_call/{bulk_call_id}/report_variables",
                "path_params": [
                    "bulk_call_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "bulk_call_id",
                    "variable_config"
                ],
                "required": [
                    "bulk_call_id",
                    "variable_config"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "cancelWorkflowExecutions",
        "description": "Cancel workflow runs. Stop runs of this workflow that are `running` or `waiting`, one or many.\nFinished runs are skipped. Steps that already ran are not undone: a sent\nmessage stays sent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "execution_ids": {
                    "description": "Run ids from `listWorkflowExecutions`.",
                    "items": {
                        "type": "integer"
                    },
                    "maxItems": 100,
                    "minItems": 1,
                    "type": "array"
                }
            },
            "required": [
                "execution_ids",
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/executions/cancel",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Cancel workflow runs",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createAgent",
        "description": "Create agent. Create an agent from a name and a context. Every other setting is optional.\n\nOptional settings: transcriber, model, voice, web search, transfer,\nend-call conditions, post-call actions (email, webhook, Omni CRM, Cloud\nWhatsApp, or a workflow), ambient background track, initial ringing\nsound and multilingual support.\n\nLeave out `model`, `transcriber` and `voice` to get your organization's\ndefaults, which always work. To pick one, use the LLM, STT or TTS provider\nlist: it shows only the models your organization can use. Any other model is\nrefused, and the error names the default to use.\n\n> **Voicemail detection is turned on per account.** If it is off for yours, ask OmniDimension support to turn it on before you configure the `voicemail` object.",
        "input_schema": {
            "type": "object",
            "properties": {
                "Idempotency-Key": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Your own unique key for this agent, for example a fresh UUID.\nSend the same key when you retry. If the first request already\ncreated the agent, you get that agent back instead of a second\none, so a request that timed out is safe to repeat. The same key\nwith a different request body is refused. Keys are kept for 24\nhours.\n"
                },
                "name": {
                    "description": "Name for the agent.",
                    "example": "Customer Support Agent",
                    "type": "string"
                },
                "welcome_message": {
                    "description": "Initial message the agent will say when answering a call.",
                    "example": "Hello! How can I help you today?",
                    "type": "string"
                },
                "is_welcome_message_dynamic": {
                    "description": "When true, the welcome message is treated as a directive the agent uses to generate a tailored greeting for each call, rather than being spoken word for word. When false, the welcome message is spoken exactly as written.",
                    "type": "boolean"
                },
                "is_welcome_message_interruption": {
                    "description": "Allow the caller to interrupt the welcome message. When false, the agent finishes speaking the welcome before listening.",
                    "type": "boolean"
                },
                "is_interruption_allowed": {
                    "description": "Global toggle for whether the caller can interrupt the agent mid-sentence at any point in the call.",
                    "type": "boolean"
                },
                "dynamic_variables": {
                    "additionalProperties": {
                        "type": "string"
                    },
                    "description": "Key/value map used to substitute placeholders in the agent's\nprompt and welcome message at call time. Reference a variable\nin your prompt with `{{variable_name}}`. Useful for\npersonalising the same agent across many calls.\n",
                    "example": {
                        "customer_name": "Jane Doe",
                        "order_id": "ORD-12345"
                    },
                    "type": "object"
                },
                "context_breakdown": {
                    "description": "The agent's prompt sections, each with `title`, `body` and optional `is_enabled`. Sending them replaces the whole list and rebuilds the prompt from the enabled sections in order: each `title` becomes a `# title` heading on its own line, with its `body` below it, the same layout the dashboard uses. A save without `context_breakdown` leaves the prompt unchanged.",
                    "items": {
                        "properties": {
                            "title": {
                                "description": "Title of the breakdown.",
                                "example": "Purpose",
                                "type": "string"
                            },
                            "body": {
                                "description": "Body of the breakdown, the detailed prompt content.",
                                "example": "This agent helps customers with product inquiries and support issues.",
                                "type": "string"
                            },
                            "is_enabled": {
                                "default": true,
                                "description": "Whether this section is included in the prompt.",
                                "type": "boolean"
                            }
                        },
                        "required": [
                            "title",
                            "body"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "call_type": {
                    "description": "`Incoming` for an agent that answers calls, `Outgoing` for one that places them, spelled exactly so. Any other value, `incoming` included, saves as `Outgoing` and the response lists it in `warnings`.",
                    "enum": [
                        "Incoming",
                        "Outgoing"
                    ],
                    "type": "string"
                },
                "timezone": {
                    "description": "IANA timezone for this agent, for example `Asia/Kolkata`. Sets the local date and time the agent works with during calls. If not set, the account timezone is used as fallback. Pass an empty string to clear it.",
                    "example": "America/New_York",
                    "type": "string"
                },
                "transcriber": {
                    "properties": {
                        "provider": {
                            "description": "The speech-to-text provider to use: a `name` from the STT providers list, which returns the ones your organization can use. Leave it out to use your organization's default transcriber.",
                            "example": "deepgram_stream",
                            "type": "string"
                        },
                        "model": {
                            "description": "Transcription model for the selected provider. For\n`deepgram_stream` this is `nova-3` or `nova-2`. Saved only\nfor `deepgram_stream`, `cartesia` and `sarvam`, and only\nwhen `provider` is in the same request.\n",
                            "example": "nova-3",
                            "type": "string"
                        },
                        "language": {
                            "description": "Language code for the transcriber. Format and supported\nvalues depend on the provider (e.g. `en-US` for Deepgram,\n`hi-IN` for Sarvam). `soniox` takes a list of codes, such as\n`[\"en\", \"hi\"]`, and an empty list detects the language. Saved only when `provider` is in the\nsame request and is `deepgram_stream`, `cartesia`, `sarvam`\nor `soniox`.\n",
                            "example": "en-US",
                            "items": {
                                "type": "string"
                            },
                            "type": [
                                "string",
                                "array"
                            ]
                        },
                        "silence_timeout_ms": {
                            "description": "Silence timeout in milliseconds.",
                            "example": 400,
                            "type": "integer"
                        },
                        "should_apply_noise_reduction": {
                            "description": "Reduce background noise on the inbound audio stream before transcription.",
                            "type": "boolean"
                        },
                        "noise_reduction_mode": {
                            "description": "How noise reduction works when it is on. `standard` removes background noise and keeps every voice on the call. `advanced` also removes other voices to focus on one primary speaker, which helps in noisy places but can cut out some words. New agents start on `standard`.",
                            "enum": [
                                "standard",
                                "advanced"
                            ],
                            "example": "advanced",
                            "type": "string"
                        },
                        "interruption_min_words": {
                            "description": "Minimum number of words the caller must say before their speech is treated as an interruption. New agents start at 3.",
                            "example": 3,
                            "minimum": 1,
                            "type": "integer"
                        },
                        "max_call_duration_in_sec": {
                            "description": "Hard upper bound on call length in seconds. The agent will end the call once this is reached.",
                            "example": 600,
                            "minimum": 1,
                            "type": "integer"
                        },
                        "first_ideal_message": {
                            "description": "First nudge spoken when the caller goes silent past the\nidle threshold. Set `is_first_ideal_message_dynamic` to\n`true` to have the LLM regenerate this each time.\n",
                            "type": "string"
                        },
                        "is_first_ideal_message_dynamic": {
                            "description": "When true, `first_ideal_message` is treated as a prompt and the LLM generates a fresh nudge each call.",
                            "type": "boolean"
                        },
                        "second_ideal_message": {
                            "description": "Second nudge spoken if silence continues after the first.",
                            "type": "string"
                        },
                        "is_second_ideal_message_dynamic": {
                            "description": "When true, `second_ideal_message` is treated as a prompt and the LLM generates a fresh nudge each call.",
                            "type": "boolean"
                        },
                        "numerals": {
                            "description": "Convert numbers from words to digits.",
                            "type": "boolean"
                        },
                        "punctuate": {
                            "description": "Add punctuation to the transcript.",
                            "type": "boolean"
                        },
                        "smart_format": {
                            "description": "Apply smart formatting to the transcript.",
                            "type": "boolean"
                        },
                        "diarize": {
                            "description": "Identify different speakers in the transcript.",
                            "type": "boolean"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the speech-to-text transcriber."
                },
                "model": {
                    "properties": {
                        "model": {
                            "description": "The language model to use: a `name` from the LLM providers list, which returns exactly the models your organization can use. Leave it out to use your organization's default model.",
                            "example": "gpt-4.1-mini",
                            "type": "string"
                        },
                        "temperature": {
                            "description": "Controls randomness in the model's output (0.0 to 1.0).",
                            "example": 0.7,
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the language model."
                },
                "voice": {
                    "dependentRequired": {
                        "provider": [
                            "voice_id"
                        ]
                    },
                    "properties": {
                        "provider": {
                            "description": "The voice provider to use: the `service` of a voice from the voices list, which returns only voices your organization can use. Send `voice_id` alongside it. `provider=featured` lists OmniDimension voices. An agent created without `voice` gets the platform default, a Cartesia voice, which every account can use.",
                            "example": "cartesia",
                            "type": "string"
                        },
                        "voice_id": {
                            "description": "The provider's voice identifier, returned in the `name` field of the voices list (not the numeric `id`). Takes effect when `provider` is sent alongside it.",
                            "example": "faf0731e-dfb9-4cfc-8119-259a79b27e12",
                            "type": "string"
                        },
                        "speech_speed": {
                            "default": 1,
                            "description": "Playback speed multiplier for the agent's voice. 1.0 is normal speed.",
                            "maximum": 2,
                            "minimum": 0.5,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the text-to-speech voice. `provider` and `voice_id` identify the voice together, so send both to change it. `provider` on its own is not accepted, and a `voice_id` on its own leaves the voice as it was. The other fields here apply independently. Leave out `provider` and `voice_id` to use your organization's default voice."
                },
                "web_search": {
                    "properties": {
                        "enabled": {
                            "description": "Enable or disable web search functionality.",
                            "type": "boolean"
                        },
                        "provider": {
                            "description": "The search provider to use.",
                            "enum": [
                                "DuckDuckGo",
                                "openAI"
                            ],
                            "example": "DuckDuckGo",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for web search capabilities."
                },
                "post_call_actions": {
                    "type": "object",
                    "additionalProperties": true,
                    "description": "Post-call actions: email, webhook, Omni CRM, WhatsApp, workflow, Google Sheets, Slack, Salesforce, HubSpot or Zoho Bigin. On an agent, add them one at a time with addPostCallAction instead. Full shape: https://docs.omnidim.io/docs/per-call-post-call-actions"
                },
                "transfer": {
                    "properties": {
                        "enabled": {
                            "type": "boolean"
                        },
                        "custom_api_enabled": {
                            "description": "Transfer through your Custom API integration.",
                            "type": "boolean"
                        },
                        "transfer_options": {
                            "description": "Where to transfer the call and under what condition. The first matching condition wins. In an agent update, sending this list replaces all saved options. Omit it to keep them unchanged, or send an empty array to clear them.",
                            "items": {
                                "properties": {
                                    "number": {
                                        "description": "Primary phone number to transfer to. Include country code with leading `+`.",
                                        "example": "+15551234567",
                                        "type": "string"
                                    },
                                    "type": {
                                        "default": "static",
                                        "description": "`static` transfers to `number`. `dynamic` lets the agent\npick a number at runtime based on the conversation.\n",
                                        "enum": [
                                            "static",
                                            "dynamic"
                                        ],
                                        "type": "string"
                                    },
                                    "backup_numbers": {
                                        "description": "Backup numbers for when the primary does not answer.\nWhether they are tried depends on the carrier: some\nnumbers bought through OmniDimension in India take one\ntransfer number only, so only `number` is dialed. Check\n`transfer.dialed` on the call log to see what was dialed.\n",
                                        "items": {
                                            "type": "string"
                                        },
                                        "type": "array"
                                    },
                                    "transfer_condition": {
                                        "description": "Natural-language condition that triggers this transfer option.",
                                        "example": "Transfer if the customer asks to speak with a human.",
                                        "type": "string"
                                    },
                                    "transfer_message": {
                                        "description": "Message the agent says to the caller before executing the transfer.",
                                        "example": "Please hold while I connect you to one of our agents.",
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "number",
                                    "transfer_condition",
                                    "transfer_message"
                                ],
                                "type": "object"
                            },
                            "type": "array"
                        }
                    },
                    "type": "object",
                    "description": "Conditional call transfer to a human agent or another number."
                },
                "end_call": {
                    "properties": {
                        "enabled": {
                            "description": "Turn ending the call on or off. Leave it out to keep the current setting. `false` also clears `condition` and `message`.",
                            "type": "boolean"
                        },
                        "condition": {
                            "description": "Natural-language condition that triggers ending the call. Only evaluated when `enabled` is true.",
                            "example": "End the call once the customer's issue is resolved.",
                            "type": "string"
                        },
                        "message": {
                            "description": "What the agent says before hanging up.",
                            "example": "Thank you for contacting us. Have a great day!",
                            "type": "string"
                        },
                        "message_type": {
                            "description": "`static` speaks `message` verbatim. `prompt` treats\n`message_prompt` as an LLM instruction and generates a\nfresh closing line each call (useful for matching the\ncaller's language and tone).\n",
                            "enum": [
                                "static",
                                "prompt"
                            ],
                            "type": "string"
                        },
                        "message_prompt": {
                            "description": "LLM prompt used to generate the closing line when `message_type` is `prompt`.",
                            "example": "End the call politely in the same language the user is speaking.",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Hang up automatically when a condition is met."
                },
                "background_track": {
                    "properties": {
                        "enabled": {
                            "description": "Whether to mix the ambient track under the agent's audio.",
                            "type": "boolean"
                        },
                        "name": {
                            "description": "Ambient track to mix under the agent.",
                            "enum": [
                                "call_center",
                                "filler",
                                "office",
                                "office_1",
                                "restaurant"
                            ],
                            "type": "string"
                        },
                        "volume": {
                            "default": 0.2,
                            "description": "Volume level on a 0–1 scale. Default 0.2.",
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        },
                        "tts_volume_reduction": {
                            "description": "Amount to drop the agent's TTS volume while the ambient track plays, on a 0–1 scale. Helps the voice cut through without raising the overall mix.",
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Ambient background noise that plays under the agent's voice."
                },
                "initial_ringing_sound_enabled": {
                    "description": "Plays a ringing tone after the call is picked up, until the agent starts speaking.",
                    "type": "boolean"
                },
                "voicemail": {
                    "properties": {
                        "enabled": {
                            "description": "Detect voicemail and leave your message instead of speaking to a machine.",
                            "type": "boolean"
                        },
                        "message": {
                            "description": "Message to leave when voicemail is detected.",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Voicemail / answering-machine handling for outbound calls. Set this with the nested object shown here; the agent object returns these values as the flat fields `voicemail_enabled` and `voicemail_message`. Voicemail detection is turned on per account. If it is off for yours, ask OmniDimension support to turn it on."
                },
                "languages": {
                    "description": "Languages the agent should support. Pass each language as a display-name string exactly as it appears in the dashboard's language picker. Unrecognized names are skipped, and the request is refused when none is recognized. The order is not kept.",
                    "example": [
                        "English (India)",
                        "Hindi"
                    ],
                    "items": {
                        "type": "string"
                    },
                    "type": "array"
                },
                "language_switch_strategy": {
                    "description": "With 2+ languages: `follow_user` (default) follows the caller, `ask_once_allow_request` asks once and switches on request, `ask_once` never switches.",
                    "enum": [
                        "follow_user",
                        "ask_once_allow_request",
                        "ask_once"
                    ],
                    "type": "string"
                },
                "language_tone_selections": {
                    "additionalProperties": {
                        "type": [
                            "integer",
                            "null"
                        ]
                    },
                    "description": "Accent per language, `{\"<language id>\": <tone id or null>}`. Get Agent lists the tones.",
                    "type": "object"
                },
                "screening_detection_enabled": {
                    "description": "Wait out a phone's call screener on outbound calls.",
                    "type": "boolean"
                },
                "memory_pool_id": {
                    "description": "Caller-memory pool id; `null` turns memory off.",
                    "type": [
                        "integer",
                        "null"
                    ]
                },
                "pre_call": {
                    "properties": {
                        "integration_id": {
                            "description": "A Custom API that finds a customer by phone number. Required to turn it on. Runs on every incoming call, so it must only read data.",
                            "type": "integer"
                        },
                        "inputs": {
                            "additionalProperties": {
                                "additionalProperties": true,
                                "type": "object"
                            },
                            "description": "What each API input gets: `{\"from\": \"caller\"}` (their number), `{\"from\": \"called\"}` or `{\"value\": \"text\"}`. Inputs named like a phone number get the caller's number anyway.",
                            "type": "object"
                        },
                        "variables": {
                            "additionalProperties": {
                                "type": "string"
                            },
                            "description": "Variable to reply path: `{\"name\": \"customer.name\"}` fills `{{name}}`. Skip it when the names match.",
                            "type": "object"
                        },
                        "unknown_caller_welcome": {
                            "description": "Said instead of `welcome_message` when one of its variables has no value. Use no variables here.",
                            "type": [
                                "string",
                                "null"
                            ]
                        }
                    },
                    "type": [
                        "object",
                        "null"
                    ],
                    "description": "Looks up an incoming caller in your API before the agent speaks, to fill `{{variables}}` in its welcome and instructions. An update keeps keys you leave out; `null` removes it all. On Jump Starter, Growth and Reseller plans. See [Set up with code](/docs/agent/call-behavior/pre-call-api/set-up-with-code)."
                }
            },
            "required": [
                "context_breakdown",
                "name"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/agents/create",
        "path_params": [],
        "query_params": [],
        "header_params": [
            "Idempotency-Key"
        ],
        "annotations": {
            "title": "Create agent",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createAgentDemoLink",
        "description": "Create a demo link for an agent. Make a public page where anyone with the link can talk to the agent, the\ndashboard's Share Demo. Share `page_url`. Only for your organization's own agents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "name": {
                    "description": "The page title visitors see.",
                    "type": "string"
                },
                "description": {
                    "description": "A line under the title.",
                    "type": "string"
                }
            },
            "required": [
                "agent_id",
                "name"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/agents/{agent_id}/demo_links",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create agent demo link",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createAgentVersion",
        "description": "Save an agent version. Save the agent's current configuration as a named version.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "name": {
                    "description": "Display name for the version.",
                    "example": "v2 pricing script",
                    "type": "string"
                },
                "note": {
                    "description": "Optional note describing the version.",
                    "example": "Shorter opener, new objection handling.",
                    "type": "string"
                }
            },
            "required": [
                "agent_id",
                "name"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/agents/{agent_id}/versions",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Save agent version",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createBulkCall",
        "description": "Create bulk call. Create a bulk-call campaign.\n\nOnly `name`, `phone_number_id` and a `contact_list` are needed to dial a\nlist now. Every other field adds one behavior: drafts, rotation, filtering,\nscheduling, retries or dynamic feeding.\n\nThe guide below the field reference shows each behavior with a working\nrequest, every refusal message with its fix, and the endpoints that operate\na running campaign.",
        "input_schema": {
            "type": "object",
            "properties": {
                "Idempotency-Key": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Your own unique key for this campaign, for example a fresh UUID.\nSend the same key when you retry. If the first request already\ncreated the campaign, you get that campaign back instead of a second\none, so nobody is called twice. The same key with a different request\nbody is refused. Keys are kept for 24 hours.\n"
                },
                "name": {
                    "description": "Name of the bulk call campaign.",
                    "example": "Customer Follow-up Campaign",
                    "type": "string"
                },
                "phone_number_id": {
                    "description": "The number this campaign calls from. With a `rotation`, the\nrotation numbers dial instead and this one is the standby.\n",
                    "example": "177",
                    "type": "string"
                },
                "bot_id": {
                    "description": "Agent that makes the campaign's calls. Any of your numbers can\ncall for it, whatever agent the number has. Leave it out to use\nthe number's outbound agent, else its inbound agent. Required\nwhen the number has no agent.\n",
                    "type": "integer"
                },
                "save_as_draft": {
                    "default": false,
                    "description": "Store the campaign without dialing; start it later with the\nstart endpoint. See Drafts in the guide below.\n",
                    "type": "boolean"
                },
                "call_conditions": {
                    "description": "Dial only the contacts that match every condition; the rest\nare kept as `Skipped`. See Filtering in the guide below.\n",
                    "items": {
                        "properties": {
                            "column": {
                                "description": "Key on the contact row to test.",
                                "example": "plan",
                                "type": "string"
                            },
                            "operator": {
                                "default": "equals",
                                "description": "`contains` is case-insensitive. `greater_than` and\n`less_than` compare numerically, and a row whose value\nis not a number fails the condition rather than\nerroring.\n",
                                "enum": [
                                    "equals",
                                    "not_equals",
                                    "contains",
                                    "greater_than",
                                    "less_than"
                                ],
                                "example": "equals",
                                "type": "string"
                            },
                            "value": {
                                "example": "pro",
                                "type": "string"
                            }
                        },
                        "required": [
                            "column",
                            "operator",
                            "value"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "rotation": {
                    "properties": {
                        "numbers": {
                            "description": "The numbers to rotate across; each must be yours and\nlisted once.\n",
                            "items": {
                                "properties": {
                                    "phone_number_id": {
                                        "description": "One of your numbers, from List phone numbers.",
                                        "example": 177,
                                        "type": "integer"
                                    },
                                    "sequence": {
                                        "default": 10,
                                        "description": "Rotation order. Lowest dials first.",
                                        "type": "integer"
                                    }
                                },
                                "required": [
                                    "phone_number_id"
                                ],
                                "type": "object"
                            },
                            "minItems": 1,
                            "type": "array"
                        },
                        "strategy": {
                            "default": "fixed_count",
                            "description": "When to move to the next number: every\n`calls_per_number` calls, on low health score, both, or\nnever.\n",
                            "enum": [
                                "fixed_count",
                                "cpr_threshold",
                                "both",
                                "none"
                            ],
                            "example": "fixed_count",
                            "type": "string"
                        },
                        "calls_per_number": {
                            "default": 50,
                            "description": "Calls before moving on. Used by `fixed_count` and `both`.",
                            "example": 50,
                            "type": "integer"
                        },
                        "health_threshold": {
                            "default": 30,
                            "description": "Health score below which a number is rotated away from.\nUsed by `cpr_threshold` and `both`.\n",
                            "type": "number"
                        },
                        "fallback": {
                            "default": "pause",
                            "description": "When every number is unhealthy: `pause` the campaign,\nor `continue_best` with the healthiest one.\n",
                            "enum": [
                                "pause",
                                "continue_best"
                            ],
                            "type": "string"
                        },
                        "call_back_from_different_number": {
                            "default": false,
                            "description": "When on, a repeat call to the same person goes out from\na different number than the one that called them last.\nNeeds two or more numbers in the pool.\n",
                            "type": "boolean"
                        }
                    },
                    "required": [
                        "numbers"
                    ],
                    "type": "object",
                    "description": "Rotate the campaign across several of your numbers, so no\nsingle number burns out. See Rotation in the guide below.\n"
                },
                "skip_known_invalid_numbers": {
                    "default": false,
                    "description": "When on, a contact is not dialed if the carrier said its\nnumber does not exist, in any campaign of your organization\nin the last 14 days. That contact shows as a failed call\nwith the reason `Invalid number` and is never retried.\n",
                    "type": "boolean"
                },
                "is_dynamic": {
                    "default": false,
                    "description": "A dynamic campaign stays alive accepting contacts via the\nadd-contact webhooks, and `contact_list` becomes optional.\n",
                    "type": "boolean"
                },
                "contact_list": {
                    "description": "Who to call. Each row needs `phone_number`; any other key\nreaches the agent as context for that one call.\n",
                    "example": [
                        {
                            "account_id": "ACC-12345",
                            "customer_name": "John Doe",
                            "phone_number": "+15551234567"
                        },
                        {
                            "account_id": "ACC-67890",
                            "customer_name": "Jane Smith",
                            "phone_number": "+15559876543",
                            "priority": "high"
                        }
                    ],
                    "items": {
                        "additionalProperties": true,
                        "properties": {
                            "phone_number": {
                                "description": "Phone number in international format (e.g., +15551234567).",
                                "example": "+15551234567",
                                "type": "string"
                            }
                        },
                        "required": [
                            "phone_number"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "is_scheduled": {
                    "default": false,
                    "description": "Whether the campaign should be scheduled for future execution.",
                    "type": "boolean"
                },
                "scheduled_datetime": {
                    "description": "Scheduled execution time in format `YYYY-MM-DD HH:MM:SS` (required if `is_scheduled` is true).",
                    "example": "2026-12-25 10:00:00",
                    "type": "string"
                },
                "timezone": {
                    "default": "UTC",
                    "description": "Timezone for scheduled execution.",
                    "example": "America/New_York",
                    "type": "string"
                },
                "concurrent_call_limit": {
                    "default": 1,
                    "description": "Maximum number of concurrent calls allowed.",
                    "minimum": 1,
                    "type": "integer"
                },
                "enabled_reschedule_call": {
                    "default": false,
                    "description": "Enable automatic call rescheduling. When enabled the system can reschedule unreachable calls.",
                    "type": "boolean"
                },
                "retry_config": {
                    "properties": {
                        "auto_retry": {
                            "default": false,
                            "type": "boolean"
                        },
                        "retry_on": {
                            "description": "Which call outcomes auto retry calls again.",
                            "items": {
                                "enum": [
                                    "no-answer",
                                    "busy",
                                    "failed",
                                    "cancelled",
                                    "voicemail_detected"
                                ],
                                "type": "string"
                            },
                            "type": "array"
                        },
                        "auto_retry_schedule": {
                            "deprecated": true,
                            "description": "Deprecated: send `retry_steps`. Still accepted: without\n`retry_steps`, `immediately` becomes a 0-minute step per\nretry, `next_day` a 1-day step per retry, and\n`scheduled_time` a step of `retry_schedule_days` and\n`retry_schedule_hours` per retry (at most 30 days).\n",
                            "enum": [
                                "immediately",
                                "next_day",
                                "scheduled_time"
                            ],
                            "type": "string"
                        },
                        "retry_schedule_days": {
                            "default": 0,
                            "deprecated": true,
                            "description": "Deprecated: send `retry_steps`. Days in each step made from `scheduled_time`.",
                            "minimum": 0,
                            "type": "integer"
                        },
                        "retry_schedule_hours": {
                            "default": 0,
                            "deprecated": true,
                            "description": "Deprecated: send `retry_steps`. Hours in each step made from `scheduled_time`.",
                            "minimum": 0,
                            "type": "integer"
                        },
                        "retry_limit": {
                            "default": 1,
                            "description": "Retry attempts, 1 to 10. With `retry_steps` it is\nignored: the number of steps is the number of retries.\nWith the deprecated schedule fields, it is how many\nsteps they become. To disable retries omit it and leave\n`auto_retry` false; never send `0`.\n",
                            "maximum": 10,
                            "minimum": 1,
                            "type": "integer"
                        },
                        "retry_steps": {
                            "description": "The retry schedule: one delay per retry, in order.\nRetry 1 waits for the first step, retry 2 for the\nsecond, and so on, and a contact gets one retry per\nstep. Each delay is at most 30 days. A retry that falls\noutside the campaign's daily calling hours waits until\nthey open again. It replaces `retry_limit` and the\ndeprecated `auto_retry_schedule`, `retry_schedule_days`\nand `retry_schedule_hours`.\n\nA `days` step can also name a time of day with `at`:\n`{\"delay\": 1, \"unit\": \"days\", \"at\": \"10:00\"}` is 10:00\nthe next day, and `{\"delay\": 0, \"unit\": \"days\", \"at\":\n\"16:00\"}` the same day at 16:00. The date and time are\nread in the calling window's timezone,\n`daily_stop_timezone`; a campaign without a window\n(`enable_daily_hard_stop` off) uses its `timezone`.\nEach retry counts from the try before it; a time that\nhas already passed moves to the next day.\n",
                            "example": [
                                {
                                    "delay": 1,
                                    "unit": "hours"
                                },
                                {
                                    "delay": 3,
                                    "unit": "hours"
                                },
                                {
                                    "at": "10:00",
                                    "delay": 1,
                                    "unit": "days"
                                },
                                {
                                    "at": "16:00",
                                    "delay": 0,
                                    "unit": "days"
                                }
                            ],
                            "items": {
                                "properties": {
                                    "delay": {
                                        "description": "How long to wait, in `unit`. `0` retries right away.",
                                        "minimum": 0,
                                        "type": "integer"
                                    },
                                    "unit": {
                                        "enum": [
                                            "minutes",
                                            "hours",
                                            "days"
                                        ],
                                        "type": "string"
                                    },
                                    "at": {
                                        "description": "Time of day, `HH:MM` (24-hour) in\n`daily_stop_timezone`, or in `timezone` when\n`enable_daily_hard_stop` is off. Only on a\n`days` step; `delay: 0` means the same day.\n",
                                        "pattern": "^([01][0-9]|2[0-3]):[0-5][0-9]$",
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "delay",
                                    "unit"
                                ],
                                "type": "object"
                            },
                            "maxItems": 10,
                            "minItems": 1,
                            "type": "array"
                        },
                        "retry_unanswered": {
                            "default": "off",
                            "description": "Also retry calls that connected but got no conversation.\n`no_reply`: the contact never spoke. `no_reply_or_short`:\nthe contact never spoke, or the call lasted at most\n`retry_unanswered_max_seconds`. `model`: the contact\nnever spoke, or post-call analysis read the transcript\nand found no real conversation. Retries follow the same\nretry steps as failed calls.\n",
                            "enum": [
                                "off",
                                "no_reply",
                                "no_reply_or_short",
                                "model"
                            ],
                            "type": "string"
                        },
                        "retry_unanswered_max_seconds": {
                            "default": 10,
                            "description": "Under `no_reply_or_short`, a call this long or shorter\n(in seconds) counts as unanswered.\n",
                            "maximum": 120,
                            "minimum": 1,
                            "type": "integer"
                        }
                    },
                    "type": "object",
                    "description": "Auto-retry configuration object containing retry settings."
                }
            },
            "required": [
                "name",
                "phone_number_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/bulk_call/create",
        "path_params": [],
        "query_params": [],
        "header_params": [
            "Idempotency-Key"
        ],
        "annotations": {
            "title": "Create bulk campaign",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "createChatSession",
        "description": "Create chat session. Open a text chat with an agent and get its greeting. Then send messages\nwith Send chat message, and call End chat session when you are done.\nA session with no message for 30 minutes ends on its own.\n\nCall this from your server: your API key must never reach a browser\nor app. [Add a chat agent to any website or app](/docs/chat-api)\nwalks through the whole flow.\n\nA `live` chat is for your customers:\n\n- talks to the agent as you last published it;\n- runs the agent's tools for real (`tool_results` is refused). Its end\n  call and transfer tools end the chat; a transfer reports the number\n  in `transferred_to` and connects nobody, so route the customer\n  yourself;\n- is listed under the `API-Chat` channel in Call Logs;\n- runs post-call analysis and the agent's post-call actions\n  (webhooks, email, connected apps), as a call does.\n\nA `test` chat (the default) is for checking an agent:\n\n- talks to the agent as you last edited it, so you can fix the agent\n  and test again before you publish;\n- never runs the agent's tools. Each tool returns what you set in\n  `tool_results`, or `{\"status\": \"ok\", \"data\": {}}` when you set\n  nothing. The end call and transfer tools still run, so you see the\n  agent end or transfer the chat;\n- is listed under the `MCP-Test` channel, apart from your real chats;\n- runs post-call analysis to extract variables, and sends nothing to\n  your webhooks, email or connected apps;\n\nEach agent reply is billed as a chat message, paid from your balance\nbefore the agent answers (see [Chat API](/docs/chat-api#cost)). A\nbalance too low for one more reply is refused with\n`insufficient_balance`. A session ends after 100 agent replies.\n\nA test chat's response also has a `briefing`: the agent's tools with\ntheir exact names and parameters (key `tool_results` by these names),\nand the dynamic variables its prompt expects, with the ones you did not\npass in `custom_variables`.\n\nTo test an agent well, play one caller goal per chat. Judge the agent\non the tools it called and their arguments (`tool_calls`) and on the\nfinal record, not only on what it said.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "description": "ID of the agent to chat with.",
                    "example": 158910,
                    "type": "integer"
                },
                "mode": {
                    "default": "test",
                    "description": "`live` for your customers (real tools and post-call actions), `test` to check the agent (scripted tools, nothing delivered).",
                    "enum": [
                        "live",
                        "test"
                    ],
                    "type": "string"
                },
                "custom_variables": {
                    "additionalProperties": true,
                    "description": "Variables that personalize the conversation, as on a call.",
                    "example": {
                        "name": "Ada"
                    },
                    "type": "object"
                },
                "tool_results": {
                    "additionalProperties": true,
                    "description": "Test chats only. What each of the agent's tools returns, keyed by\ntool name. The agent sees the value as the tool's result. Script a\nfailure as `{\"status\": \"error\", \"error\": \"<short_code>\"}`. A tool you\nleave out returns `{\"status\": \"ok\", \"data\": {}}`.\n",
                    "example": {
                        "book_appointment": {
                            "error": "calendar_unavailable",
                            "status": "error"
                        },
                        "lookup_order": {
                            "data": {
                                "state": "shipped"
                            },
                            "status": "ok"
                        }
                    },
                    "type": "object"
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/chat/sessions/create",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Start a chat with an agent",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createCustomApiIntegration",
        "description": "Create a custom API integration. Save a call to your own HTTP endpoint as an integration.\n\nAttach it to an agent with `agentIntegrationActions` with `action` `attach`. The agent calls the\nendpoint during a call when the conversation needs it, then uses the\nresponse in its reply. The agent fills parameters marked `isLLMGenerated`\nfrom the conversation.\n\nTo look up callers before the agent speaks, do not attach it. Send its id as\n`pre_call.integration_id` when you create or update the agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "description": "A name for the integration.",
                    "type": "string"
                },
                "description": {
                    "description": "What the endpoint does. The agent reads this to decide\nwhen to call it, so say what it returns and when it is useful.\n",
                    "type": "string"
                },
                "url": {
                    "format": "uri",
                    "type": "string"
                },
                "method": {
                    "enum": [
                        "GET",
                        "POST",
                        "PUT",
                        "PATCH",
                        "DELETE"
                    ],
                    "type": "string"
                },
                "query_params": {
                    "description": "Query string parameters.",
                    "items": {
                        "description": "One query or body parameter of a custom API. With `isLLMGenerated`\ntrue the agent fills the value from the conversation, guided by\n`description`. With it false, the text in `description` is sent as a\nfixed value.\n",
                        "properties": {
                            "key": {
                                "description": "The parameter name your endpoint expects.",
                                "type": "string"
                            },
                            "description": {
                                "description": "What the agent should put here, or the fixed value when `isLLMGenerated` is false.",
                                "type": "string"
                            },
                            "type": {
                                "default": "string",
                                "enum": [
                                    "string",
                                    "number",
                                    "boolean",
                                    "object",
                                    "array"
                                ],
                                "type": "string"
                            },
                            "required": {
                                "description": "Whether the agent must supply this parameter.",
                                "type": "boolean"
                            },
                            "isLLMGenerated": {
                                "default": true,
                                "description": "Let the agent fill this value from the conversation.",
                                "type": "boolean"
                            },
                            "children": {
                                "description": "Nested fields of an `object` or `array` body parameter. Query parameters have no children.",
                                "items": {
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "required": [
                            "key"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "body_params": {
                    "description": "Request body fields, sent as JSON. A GET request sends no\nbody. Every request with a body also carries the call's\n`from_number`, `to_number` and `call_sid`.\n",
                    "items": {
                        "description": "One query or body parameter of a custom API. With `isLLMGenerated`\ntrue the agent fills the value from the conversation, guided by\n`description`. With it false, the text in `description` is sent as a\nfixed value.\n",
                        "properties": {
                            "key": {
                                "description": "The parameter name your endpoint expects.",
                                "type": "string"
                            },
                            "description": {
                                "description": "What the agent should put here, or the fixed value when `isLLMGenerated` is false.",
                                "type": "string"
                            },
                            "type": {
                                "default": "string",
                                "enum": [
                                    "string",
                                    "number",
                                    "boolean",
                                    "object",
                                    "array"
                                ],
                                "type": "string"
                            },
                            "required": {
                                "description": "Whether the agent must supply this parameter.",
                                "type": "boolean"
                            },
                            "isLLMGenerated": {
                                "default": true,
                                "description": "Let the agent fill this value from the conversation.",
                                "type": "boolean"
                            },
                            "children": {
                                "description": "Nested fields of an `object` or `array` body parameter. Query parameters have no children.",
                                "items": {
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "required": [
                            "key"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "request_timeout": {
                    "default": 10,
                    "description": "Seconds to wait for your endpoint before the agent moves on.",
                    "type": "integer"
                }
            },
            "required": [
                "method",
                "name",
                "url"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/integrations/custom-api",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create custom API integration",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createSession",
        "description": "Create session. Create a short-lived voice session and get a `ws_url` for one conversation.\n\nThis is step 1 of 2. Creating the session starts no audio. The client then\nconnects to `ws_url` over WebSocket to talk.\n\nCall this endpoint from your server with your API key. Return only `ws_url`\nto your client, and never the API key. The `ws_url` is single-use and\nexpires, so it is safe to hand to your client. For how to connect and talk,\nsee \"Connect the client and talk\" below the request details.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "description": "ID of the agent the session talks to.",
                    "example": 158910,
                    "type": "integer"
                },
                "type": {
                    "default": "voice",
                    "description": "The session type. Only `voice` is supported.",
                    "enum": [
                        "voice"
                    ],
                    "example": "voice",
                    "type": "string"
                },
                "custom_variables": {
                    "additionalProperties": true,
                    "properties": {
                        "__languages": {
                            "description": "Languages this session runs in, replacing the agent's\nconfigured list. The first entry is the language the\nvisitor is greeted in. Send an array, or a pipe-separated\nstring such as `Hindi|English`.\n",
                            "example": "Hindi|Gujarati|English",
                            "oneOf": [
                                {
                                    "items": {
                                        "type": "string"
                                    },
                                    "type": "array"
                                },
                                {
                                    "type": "string"
                                }
                            ],
                            "type": [
                                "array",
                                "string"
                            ]
                        },
                        "__post_call_actions": {
                            "type": "object",
                            "additionalProperties": true,
                            "description": "Post-call actions for this session only, in the same shape\nas `post_call_actions` on agent create. Email and webhook\nonly. They replace the agent's own post-call actions for\nthis session. Items that cannot be used are skipped and\nlisted in `post_call_actions_ignored`.\nPost-call actions: email, webhook, Omni CRM, WhatsApp, workflow, Google Sheets, Slack, Salesforce, HubSpot or Zoho Bigin. On an agent, add them one at a time with addPostCallAction instead. Full shape: https://docs.omnidim.io/docs/per-call-post-call-actions"
                        }
                    },
                    "type": "object",
                    "description": "Per-session variables that personalize the conversation.\nSet server-side, so visitors cannot tamper with them.\nTwo reserved keys are read as instructions for this session\nand never reach the agent: `__languages` and\n`__post_call_actions`.\n",
                    "example": {
                        "name": "Demo User"
                    }
                },
                "metadata": {
                    "additionalProperties": true,
                    "description": "Key-value pairs stored on the session for your own\ntracking (e.g. CRM or lead IDs). Not shared with the\nagent; echoed back as `metadata` in the post-call\nwebhook so you can correlate results with your records.\n",
                    "example": {
                        "crm_lead_id": "lead_9876",
                        "source": "website_form"
                    },
                    "type": "object"
                }
            },
            "required": [
                "agent_id",
                "type"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/sessions/create",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create voice session",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createSupportCase",
        "description": "Create support case. File a support case for the signed-in customer. Only after the customer\nhas seen and confirmed the pre-filled form. The customer gets the usual\nacknowledgement email. Limited to a few cases per hour.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "maxLength": 200
                },
                "description": {
                    "type": "string",
                    "maxLength": 10000,
                    "description": "What happened, in the customer's words plus the findings in plain words."
                },
                "type": {
                    "type": "string",
                    "enum": [
                        "bug",
                        "feature_request"
                    ]
                },
                "priority": {
                    "type": "string",
                    "enum": [
                        "critical",
                        "high",
                        "medium"
                    ],
                    "default": "medium"
                },
                "call_log_ids": {
                    "type": "array",
                    "maxItems": 20,
                    "items": {
                        "type": "integer"
                    },
                    "description": "The customer's call logs this case is about."
                },
                "agent_ids": {
                    "type": "array",
                    "maxItems": 20,
                    "items": {
                        "type": "integer"
                    },
                    "description": "The customer's agents this case is about."
                }
            },
            "required": [
                "description",
                "title",
                "type"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/support/cases",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create support case",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "operator_only": true
    },
    {
        "name": "createWhatsappCampaign",
        "description": "Create a campaign. Create a draft campaign from an approved template. It sends nothing until\nyou launch it.\n\nAdd contacts and launch it with the next calls. Scheduling is not offered.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "maxLength": 255,
                    "type": "string"
                },
                "phone_number_id": {
                    "type": "integer"
                },
                "template_id": {
                    "description": "An approved template on that number.",
                    "type": "integer"
                },
                "campaign_mode": {
                    "default": "broadcast",
                    "description": "`broadcast_reply` lets the agent answer replies. It needs an agent.",
                    "enum": [
                        "broadcast",
                        "broadcast_reply"
                    ],
                    "type": "string"
                },
                "agent_id": {
                    "description": "The agent that answers replies.",
                    "type": "integer"
                },
                "data_source": {
                    "default": "csv",
                    "enum": [
                        "csv",
                        "webhook"
                    ],
                    "type": "string"
                },
                "is_dynamic": {
                    "default": false,
                    "type": "boolean"
                },
                "variable_mapping": {
                    "additionalProperties": true,
                    "description": "Template field to contact field or static text.",
                    "type": "object"
                }
            },
            "required": [
                "name",
                "phone_number_id",
                "template_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/campaigns",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create WhatsApp campaign",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createWhatsappTemplate",
        "description": "Create a template. Create a message template on a direct Meta number and send it to WhatsApp\nfor review.\n\nIt answers the new template with status `pending`. WhatsApp usually\nreviews it within minutes. Run `syncWhatsappTemplates` later to see the\nresult. Only an `approved` template can be sent.\n\nThe number must list `template_create` in its capabilities.\n\nFor an image or document header, upload the file with\n`POST /whatsapp/media` first and pass its `media_id` in `header_media`.\nAI assistants connected through MCP can't upload files, so they create\ntext headers only. Create a video header, an authentication template, or\na link that changes per message in the dashboard.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "name": {
                    "description": "Lower-case letters, digits and underscores, such as `order_update`. It must not be on the number already, in any language.",
                    "pattern": "^[a-z0-9_]{1,512}$",
                    "type": "string"
                },
                "language": {
                    "description": "WhatsApp language code, such as `en`, `en_US` or `hi`.",
                    "pattern": "^[a-z]{2,3}(_[A-Z]{2})?$",
                    "type": "string"
                },
                "category": {
                    "description": "`utility` is for an update the customer expects, such as an order or\nappointment. `marketing` is for anything else. WhatsApp can change the\ncategory when it reviews the template.\n",
                    "enum": [
                        "marketing",
                        "utility"
                    ],
                    "type": "string"
                },
                "header": {
                    "description": "Optional header text. It can hold one placeholder, `{{1}}`. Send `header` or `header_media`, not both.",
                    "type": "string"
                },
                "header_example": {
                    "description": "Sample value for the header's `{{1}}`. Required when the header has one.",
                    "type": "string"
                },
                "body": {
                    "description": "The message text. Placeholders are numbered from `{{1}}` with no\ngaps, such as `Hi {{1}}, your order {{2}} has shipped.`\n",
                    "type": "string"
                },
                "body_examples": {
                    "description": "One sample value per body placeholder, in order. Required when the body has placeholders.",
                    "items": {
                        "type": "string"
                    },
                    "type": "array"
                },
                "footer": {
                    "description": "Optional footer text, with no placeholders.",
                    "type": "string"
                },
                "buttons": {
                    "items": {
                        "properties": {
                            "type": {
                                "enum": [
                                    "quick_reply",
                                    "url",
                                    "phone_number"
                                ],
                                "type": "string"
                            },
                            "text": {
                                "description": "The button label.",
                                "type": "string"
                            },
                            "url": {
                                "description": "Required for `url`. A fixed link, with no placeholder.",
                                "type": "string"
                            },
                            "phone_number": {
                                "description": "Required for `phone_number`, in international format, such as `+919876543210`.",
                                "type": "string"
                            }
                        },
                        "required": [
                            "type",
                            "text"
                        ],
                        "type": "object"
                    },
                    "maxItems": 10,
                    "minItems": 1,
                    "type": "array"
                }
            },
            "required": [
                "body",
                "category",
                "language",
                "name",
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/numbers/{number_id}/templates",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create WhatsApp template",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "createWorkflow",
        "description": "Create a workflow. Create a workflow with a draft.\n\nWithout `graph`, the draft holds one `trigger` node, ready for\n`editWorkflow` ops. Pass `graph` only to start from a complete graph. The\nresponse carries the `revision` you need to edit.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {
                    "description": "A non-empty name.",
                    "type": "string"
                },
                "graph": {
                    "description": "A complete graph to start a workflow from, in the same shape `getWorkflow`\nreturns under `draft`. A workflow you read can be sent back as a new one.\nIt is built with the same checks as `editWorkflow` ops. Most callers skip it\nand build with `editWorkflow` instead.\n",
                    "properties": {
                        "nodes": {
                            "items": {
                                "properties": {
                                    "id": {
                                        "description": "Lowercase letters, digits and underscores, starting with a letter. Later nodes read this node's output as `{{ context.<id>.<field> }}`.",
                                        "type": "string"
                                    },
                                    "type": {
                                        "description": "A node type from `listWorkflowNodeTypes`.",
                                        "type": "string"
                                    },
                                    "label": {
                                        "type": "string"
                                    },
                                    "position": {
                                        "properties": {
                                            "x": {
                                                "type": "number"
                                            },
                                            "y": {
                                                "type": "number"
                                            }
                                        },
                                        "type": "object"
                                    },
                                    "config": {
                                        "additionalProperties": true,
                                        "description": "The node's settings. The fields come from `getWorkflowNodeType`.",
                                        "type": "object"
                                    }
                                },
                                "required": [
                                    "id",
                                    "type"
                                ],
                                "type": "object"
                            },
                            "type": "array"
                        },
                        "edges": {
                            "items": {
                                "properties": {
                                    "from": {
                                        "description": "Id of the node the edge starts at.",
                                        "type": "string"
                                    },
                                    "to": {
                                        "description": "Id of the node the edge ends at.",
                                        "type": "string"
                                    },
                                    "handle": {
                                        "description": "The output of the `from` node. Omit it, or send `default`, for a plain node's only output.",
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "from",
                                    "to"
                                ],
                                "type": "object"
                            },
                            "type": "array"
                        }
                    },
                    "required": [
                        "nodes",
                        "edges"
                    ],
                    "type": "object"
                }
            },
            "required": [
                "name"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Create workflow",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deactivateWorkflow",
        "description": "Deactivate a workflow. Turn the published workflow off.\n\nReal events stop running it. The workflow and its draft stay. Use\n`activateWorkflow` to turn it back on.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/deactivate",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Turn workflow off",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deleteAgent",
        "description": "Delete agent. Permanently delete an agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/agents/{agent_id}",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete agent",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deleteClonedVoice",
        "description": "Delete a cloned voice. Delete a cloned voice and remove it from the provider. A voice that is\nstill `processing` cannot be deleted.",
        "input_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "integer",
                    "description": "Id of the cloned voice."
                }
            },
            "required": [
                "voice_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/voices/{voice_id}",
        "path_params": [
            "voice_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete cloned voice",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deleteKnowledgeBaseFile",
        "description": "Delete file from knowledge base. Permanently delete a file. Removes it from any attached agents. Cannot be undone.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_id": {
                    "description": "ID of the file to delete.",
                    "example": 17686,
                    "type": "integer"
                }
            },
            "required": [
                "file_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/knowledge_base/delete",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete knowledge base file",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deletePostCallAction",
        "description": "Delete a post-call action. Remove one post-call action from the agent. The agent's other actions are not changed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "action_id": {
                    "type": "integer",
                    "description": "The ID of the post-call action."
                }
            },
            "required": [
                "action_id",
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/agents/{agent_id}/post-call-actions/{action_id}",
        "path_params": [
            "agent_id",
            "action_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete a post-call action",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deleteWhatsappTemplate",
        "description": "Delete a template. Delete one template from WhatsApp and from your list.\n\nIt deletes only that language of the template. A post-call action that\nuses it stops sending it. A template that a campaign uses is not deleted:\ndelete the campaign first. This cannot be undone, so confirm with the user\nfirst.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "template_id": {
                    "type": "integer",
                    "description": "The template's `id` from `listWhatsappTemplates`."
                }
            },
            "required": [
                "number_id",
                "template_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/whatsapp/numbers/{number_id}/templates/{template_id}",
        "path_params": [
            "number_id",
            "template_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete WhatsApp template",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "deleteWorkflow",
        "description": "Delete a workflow. Delete a workflow and stop its published version.\n\nThis cannot be undone, so confirm with the user first. To stop it without\ndeleting, use `deactivateWorkflow`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/workflows/{workflow_id}",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Delete workflow",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "diffAgentVersion",
        "description": "Diff an agent version. Get a record-level diff for one agent version.\n\nBy default it compares this version with the one before it. Use\n`against=current` to compare with the live config, which shows what\nrestoring this version would change. Use `against=<number>` to compare with\nanother version.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "version_number": {
                    "type": "integer",
                    "description": "The version number, as returned in `version_number` from the list or save endpoints."
                },
                "against": {
                    "type": "string",
                    "description": "What to compare against. Omit or `previous` for the version before this one (the default). `current` for the agent's live config. A version number to compare with that version."
                }
            },
            "required": [
                "agent_id",
                "version_number"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents/{agent_id}/versions/{version_number}/diff",
        "path_params": [
            "agent_id",
            "version_number"
        ],
        "query_params": [
            "against"
        ],
        "header_params": [],
        "annotations": {
            "title": "Diff agent version",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "dispatchCall",
        "description": "Dispatch call. Start a call to a phone number with an agent.\n\nThe phone number must include a country code with a leading plus.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "description": "The ID of the agent that will handle the call.",
                    "example": 158910,
                    "type": "integer"
                },
                "to_number": {
                    "description": "The phone number to call. Must include country code (e.g., +15551234567).",
                    "example": "+15551234567",
                    "type": "string"
                },
                "from_number_id": {
                    "description": "Id of a phone number on your account to place the call from (see\nthe phone number list endpoint). Omit it and the call goes out\nfrom a number you set to make this agent's calls (its outbound\nagent), when both numbers have the same country code;\notherwise from the platform's default number.\n",
                    "example": 23,
                    "type": "integer"
                },
                "call_context": {
                    "additionalProperties": true,
                    "description": "Optional context information as key-value pairs to be passed to the agent during the call. Can contain any custom fields relevant to your use case.",
                    "example": {
                        "account_id": "A-2031",
                        "last_order": "2026-04-15",
                        "user_name": "Jane Doe"
                    },
                    "type": "object"
                },
                "metadata": {
                    "additionalProperties": true,
                    "description": "Key-value pairs stored on the call for your own tracking\n(e.g. CRM or lead IDs). Not shared with the agent; echoed\nback as `metadata` in the post-call webhook so you can\ncorrelate results with your records.\n",
                    "example": {
                        "crm_lead_id": "lead_9876",
                        "source": "website_form"
                    },
                    "type": "object"
                },
                "__languages": {
                    "description": "Languages this call runs in, replacing the agent's configured\nlist for this call only. The first entry is the language the\ncall opens in. Send an array, or a pipe-separated string such\nas `Hindi|English`. Names the platform does not recognize are\nskipped and listed in `languages_ignored`.\n",
                    "example": [
                        "Tamil",
                        "English"
                    ],
                    "oneOf": [
                        {
                            "items": {
                                "type": "string"
                            },
                            "type": "array"
                        },
                        {
                            "type": "string"
                        }
                    ],
                    "type": [
                        "array",
                        "string"
                    ]
                },
                "__post_call_actions": {
                    "type": "object",
                    "additionalProperties": true,
                    "description": "Post-call actions for this call only, in the same shape as\n`post_call_actions` on agent create. Email and webhook only.\nThey replace the agent's own post-call actions for this call;\nthe agent is not changed. Items that cannot be used are\nskipped and listed in `post_call_actions_ignored`, and the\ncall still goes out. Can also be sent inside `call_context`.\nPost-call actions: email, webhook, Omni CRM, WhatsApp, workflow, Google Sheets, Slack, Salesforce, HubSpot or Zoho Bigin. On an agent, add them one at a time with addPostCallAction instead. Full shape: https://docs.omnidim.io/docs/per-call-post-call-actions"
                }
            },
            "required": [
                "agent_id",
                "to_number"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/dispatch",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Dispatch call",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "editWorkflow",
        "description": "Edit a workflow draft. Change the draft with a list of `ops`.\n\nOps add, update, move or delete nodes, and connect or disconnect them. They\napply all together or not at all. Send the `revision` from your last read.\nOn `409 revision_conflict`, read the workflow again and retry.\n\nSecrets read back as `********`. Send them back unchanged to keep the stored\nvalue. This edits the draft only. Use `publishWorkflow` to make it live.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "revision": {
                    "description": "The `draft.revision` from your last `getWorkflow` or edit.",
                    "type": "string"
                },
                "ops": {
                    "items": {
                        "description": "One edit to the draft. Set `op` and the fields that op uses.\n\n| `op` | Fields | Effect |\n|---|---|---|\n| `add_node` | `id`, `type`, `label?`, `config?`, `after?`, `handle?`, `position?` | Adds a node. With `after`, it also connects it to that node (on output `handle`). |\n| `update_node` | `id`, `config?`, `label?` | Merges `config` keys into the node. A `null` value removes a key. |\n| `move_node` | `id`, `position` | Moves a node on the canvas. |\n| `delete_node` | `id` | Deletes a node and its edges. |\n| `connect` | `from`, `to`, `handle?` | Adds an edge. |\n| `disconnect` | `from`, `to`, `handle?` | Removes an edge. |\n",
                        "properties": {
                            "op": {
                                "enum": [
                                    "add_node",
                                    "update_node",
                                    "move_node",
                                    "delete_node",
                                    "connect",
                                    "disconnect"
                                ],
                                "type": "string"
                            },
                            "id": {
                                "description": "Node id. For `add_node`, lowercase letters, digits and underscores, starting with a letter. It must be new.",
                                "type": "string"
                            },
                            "type": {
                                "description": "`add_node`: a node type from `listWorkflowNodeTypes`.",
                                "type": "string"
                            },
                            "label": {
                                "description": "`add_node`, `update_node`: the name shown on the canvas.",
                                "type": "string"
                            },
                            "config": {
                                "additionalProperties": true,
                                "description": "`add_node`, `update_node`: the node's settings. The fields come from\n`getWorkflowNodeType`. Send a secret back as `********` to keep the\nstored value.\n",
                                "type": "object"
                            },
                            "after": {
                                "description": "`add_node`: id of the node to connect the new node to.",
                                "type": "string"
                            },
                            "handle": {
                                "description": "`add_node`, `connect`, `disconnect`: the output of the source node. Omit for the default output.",
                                "type": "string"
                            },
                            "position": {
                                "properties": {
                                    "x": {
                                        "type": "number"
                                    },
                                    "y": {
                                        "type": "number"
                                    }
                                },
                                "type": "object",
                                "description": "`add_node`, `move_node`: canvas position. `add_node` places the node for you if you omit it."
                            },
                            "from": {
                                "description": "`connect`, `disconnect`: id of the node the edge starts at.",
                                "type": "string"
                            },
                            "to": {
                                "description": "`connect`, `disconnect`: id of the node the edge ends at.",
                                "type": "string"
                            }
                        },
                        "required": [
                            "op"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "name": {
                    "description": "Rename the workflow.",
                    "type": "string"
                }
            },
            "required": [
                "ops",
                "revision",
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "PATCH",
        "path": "/workflows/{workflow_id}",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Edit workflow draft",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "endChatSession",
        "description": "End chat session. Save the chat and start post-call analysis (and, in a live chat, the\nagent's post-call actions). Ending a chat twice is harmless. A session\nwith no message for 30 minutes is ended for you. Then call Get chat session until `analysis_status` is\n`done` to read the full record.",
        "input_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "integer",
                    "description": "The `session_id` from Create chat session."
                }
            },
            "required": [
                "session_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/chat/sessions/{session_id}/end",
        "path_params": [
            "session_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "End a chat",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "fetchBulkCalls",
        "description": "Fetch bulk calls. List bulk-call campaigns with pagination and optional status filter.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "type": "integer",
                    "description": "Page number for pagination."
                },
                "pagesize": {
                    "default": 10,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Items per page (max 150)."
                },
                "status": {
                    "type": "string",
                    "description": "Filter by status (e.g. completed)."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/bulk_call",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize",
            "status"
        ],
        "header_params": [],
        "annotations": {
            "title": "List bulk campaigns",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getAccountBalance",
        "description": "Get account balance. Read your organization's wallet balance, plan and auto-recharge state.\n\nThe response also has the minutes the balance buys at your rates and your\nconcurrency headroom.\n\nCall it before a campaign, or on a schedule, so you learn about low credit\nhere and not from a call failing with `402 payment_required`.\n\nThe response always describes the organization the API key belongs to. There\nis no parameter for another account. Resellers read a client's figures\nthrough the Reseller endpoints.\n\nCalls stop when the balance reaches zero. Turn on auto-recharge in the\ndashboard to top up before that happens.\n\nThe API key's user needs Billing access in your organization. If you get a\n`403`, an administrator can grant it when Billing is enabled for your\norganization. When it is not, contact support.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/account/balance",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get account balance",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getAgent",
        "description": "Get agent. Get one agent by ID.\n\nThe response includes `can_publish`: whether [version\nhistory](/docs/api-reference/agents/listAgentVersions) is on for the agent's\norganization.\n\nThe response uses stored field names, such as `context_title` and\n`voice_external_id`. `updateAgent` takes the names in its own request\nbody instead, such as `context_breakdown[].title` and `voice.voice_id`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents/{agent_id}",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get agent",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getBalanceHistory",
        "description": "Get balance history. Every change to your organization's balance, newest first: each call\ncharge, recharge, phone number purchase or renewal, subscription\ncredit, reward and adjustment, with the signed amount and the balance\nright after it.\n\nUse it to find out where credit went, or when a top-up landed. The\ndashboard's usage statement shows the same entries as totals per day\nand per kind.\n\nDays are in your account's time zone. Without dates you get the last 31\ndays; a range covers at most 31 days. The API key's user needs Billing\naccess in your organization.",
        "input_schema": {
            "type": "object",
            "properties": {
                "date_from": {
                    "example": "2026-11-01",
                    "format": "date",
                    "type": "string",
                    "description": "First day (`YYYY-MM-DD`). Defaults to 30 days before `date_to`."
                },
                "date_to": {
                    "example": "2026-11-27",
                    "format": "date",
                    "type": "string",
                    "description": "Last day (`YYYY-MM-DD`), included. Defaults to today."
                },
                "pageno": {
                    "default": 1,
                    "maximum": 10000,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page number."
                },
                "pagesize": {
                    "default": 50,
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Entries per page."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/account/balance/history",
        "path_params": [],
        "query_params": [
            "date_from",
            "date_to",
            "pageno",
            "pagesize"
        ],
        "header_params": [],
        "annotations": {
            "title": "Get balance history",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getBulkCall",
        "description": "Bulk call details. Get detailed information about a bulk-call campaign.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "include_history": {
                    "default": false,
                    "type": "boolean",
                    "description": "`true` adds the 50 latest activity entries as `details.history`."
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/bulk_call/{bulk_call_id}",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [
            "include_history"
        ],
        "header_params": [],
        "annotations": {
            "title": "Get bulk campaign",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getBulkCallLiveStatus",
        "description": "Bulk call live status. Real-time status of a running bulk-call campaign.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/bulk-call/{bulk_call_id}/live-status",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get campaign live status",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getCallEvents",
        "description": "Get call events. What happened on one call, step by step: what the caller and the agent\nsaid, how long the agent took to reply, the tools it ran, transfers,\nvoicemail, language switches, interruptions, errors, and how the call\nended.\n\nUse it to find out why a call went the way it did: why it hung up, why\na transfer failed, or where the agent was slow.\n\nFor a transfer, read `transfer`: `dialed` is the numbers the carrier\nwas given, `status` says whether anyone answered (`answered`,\n`not_answered`, `caller_hung_up`, `not_started`, `unknown`), and\n`fail_reason` is the carrier's reason. `end_reason: transferred` only\nmeans the call was handed off, not that it was answered.\n\nCalls older than 30 days have no timeline. For those,\n`timeline_available` is `false` and `turns` holds the transcript only.",
        "input_schema": {
            "type": "object",
            "properties": {
                "call_log_id": {
                    "type": "integer",
                    "description": "Id of the call log, as returned by the call log list."
                }
            },
            "required": [
                "call_log_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/logs/{call_log_id}/events",
        "path_params": [
            "call_log_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get call events",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getCallLog",
        "description": "Get call log. Detailed information about a specific call (duration, status, transcript, sentiment, extracted variables, and `post_call_override`: the post-call actions it was dialed with, which replace the agent's own for that call). For a transferred call, read `transfer` to see which numbers were dialed and whether anyone answered (`transfer.status`).",
        "input_schema": {
            "type": "object",
            "properties": {
                "call_log_id": {
                    "type": "integer",
                    "description": "Id of the call log, as returned by the call log list."
                }
            },
            "required": [
                "call_log_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/logs/{call_log_id}",
        "path_params": [
            "call_log_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get call log",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getChatSession",
        "description": "Get chat session. The session's state and, once it has ended, its full record in the\nsame shape as Get call log: transcript, per-turn tool calls and\ntimings, extracted variables, summary and sentiment. Analysis takes a\nfew seconds after the end; poll until `analysis_status` is `done`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "integer",
                    "description": "The `session_id` from Create chat session."
                }
            },
            "required": [
                "session_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/chat/sessions/{session_id}",
        "path_params": [
            "session_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get a chat's record",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getClonedVoice",
        "description": "Get a cloned voice. One cloned voice, including its creation `status`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "integer",
                    "description": "Id of the cloned voice."
                }
            },
            "required": [
                "voice_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/voices/{voice_id}",
        "path_params": [
            "voice_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get cloned voice",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getIntegration",
        "description": "Get an integration. Read one of your integrations by id, with all its fields. Stored\ncredentials read `********`, as in List integrations.",
        "input_schema": {
            "type": "object",
            "properties": {
                "integration_id": {
                    "type": "integer",
                    "description": "The integration's id, from List integrations."
                }
            },
            "required": [
                "integration_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/integrations/{integration_id}",
        "path_params": [
            "integration_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get an integration",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getMemoryCaller",
        "description": "Get what is remembered about a caller. One caller and what each memory pool knows about them: the profile, the\nrecent conversations, and `block_preview`, the exact text agents on that\npool are given when this person next calls.",
        "input_schema": {
            "type": "object",
            "properties": {
                "caller_id": {
                    "type": "integer",
                    "description": "The caller's `id` from `listMemoryCallers`."
                }
            },
            "required": [
                "caller_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/caller_memory/callers/{caller_id}",
        "path_params": [
            "caller_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get caller memory",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getPlanAndAddons",
        "description": "Get plan and add-ons. Read your organization's plan: its status and renewal or expiry date,\nyour concurrency add-ons, your concurrency limit, which plan features\nyou have, and the phone numbers that renew in the next 14 days with\nwhether your balance covers each renewal. It also says when your\norganization was created, whether it is paid, and how many calls it\nmade in the last 7 and 30 days.\n\nYour balance and rates are on Get account balance.\n\nThe API key's user needs Billing access in your organization. If\nyou get a `403`, an administrator can grant it when Billing is\nenabled for your organization. When it is not, contact support.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/account/plan",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get plan and add-ons",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getReferrals",
        "description": "Get referrals. Your referral link, how many people joined through it, how many\nrewards you earned, and your most recent referrals with the status of\neach reward. A reward on hold says so in `status_text`.\n\n`program_available` is `false` when referral rewards are not offered\nto your account.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/referrals",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get referrals",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getSupportCase",
        "description": "Get support case. One support case you filed, with its public thread: the messages you\nand support exchanged, as your ticket page shows them. Internal notes\nare never included. A case you didn't file returns `404`, and so does\nany case for a white-label account. `user_id` is not accepted (`400`).",
        "input_schema": {
            "type": "object",
            "properties": {
                "case_number": {
                    "type": "string",
                    "description": "The case number, as List support cases returns it."
                }
            },
            "required": [
                "case_number"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/support/cases/{case_number}",
        "path_params": [
            "case_number"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get support case",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getVoice",
        "description": "Get voice details. Detailed metadata for a specific voice.",
        "input_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "integer",
                    "description": "Numeric id of the voice, as returned in the `id` field of the voices list."
                }
            },
            "required": [
                "voice_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/providers/voice/{voice_id}",
        "path_params": [
            "voice_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get voice",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappCalling",
        "description": "Get calling settings. Get whether calling is on for this number and whether it can be turned on.\n\nThe response lists the checks. A failing check does not fail the request: it\nstays `200` and names the check that blocks. Meta Cloud numbers only. Your\nplan must include calling.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/calling",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp calling setting",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappCampaign",
        "description": "Get a campaign. Get one campaign with its counts and analytics.\n\nAnalytics include per-source figures and failed contacts grouped by reason.\n`delivery_rate` and `read_rate` are null on a number that does not report\nreceipts.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp campaign, from `listWhatsappCampaigns`."
                }
            },
            "required": [
                "campaign_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/campaigns/{campaign_id}",
        "path_params": [
            "campaign_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp campaign",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappConversation",
        "description": "Get a conversation. Get one conversation: owner, 24-hour window, opt-out state and unread count.\n\nPoll it while a person is answering.",
        "input_schema": {
            "type": "object",
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "A conversation id: the number id, a dash, then the customer's phone\ndigits, such as `412-919876543210`. From\n[listWhatsappConversations](/docs/api-reference/whatsapp/listWhatsappConversations).\n"
                }
            },
            "required": [
                "conversation_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/conversations/{conversation_id}",
        "path_params": [
            "conversation_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp conversation",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappMessage",
        "description": "Get a message. Get one message with its `timeline` of delivery and read steps, oldest\nfirst.\n\nPoll it after a send to learn whether the message was delivered and read. It\nalso shows what the send cost once charged.",
        "input_schema": {
            "type": "object",
            "properties": {
                "message_id": {
                    "type": "integer",
                    "description": "Id of a message, from `listWhatsappMessages` or a send response."
                }
            },
            "required": [
                "message_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/messages/{message_id}",
        "path_params": [
            "message_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp message",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappNumber",
        "description": "Get a WhatsApp number. Get one number with its status, quality, messaging limit and what it can\nsend.\n\nA number in another workspace answers `404`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp number",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappNumberInsights",
        "description": "Get number insights. Analytics for one number over the last 7, 30 or 90 days, in the key\nuser's time zone: conversations, messages, reply, delivery, read and\nfailure rates, the same figures for the period before, a daily series,\nwhat needs attention, the agent's work, top templates and health.\n\nA rate the provider cannot report is `null`, never 0. `details.spend`\nis `null` unless the key's user can see billing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "days": {
                    "default": 30,
                    "enum": [
                        7,
                        30,
                        90
                    ],
                    "type": "integer",
                    "description": "How many days, ending now."
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/insights",
        "path_params": [
            "number_id"
        ],
        "query_params": [
            "days"
        ],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp number insights",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWhatsappNumberSettings",
        "description": "Get number settings. A number's settings: its name, whether the agent replies, the reply\ntouches, the welcome prompts and commands, and the inbound workflow.\n\n`automation` is `null` on numbers that are not Meta Cloud, and when Meta\ncould not be read right now.\n\n`inbound_workflow` is the published workflow whose `whatsapp_inbound`\ntrigger names this number. It takes customers' images, videos, documents\nand audio; text still goes to the agent. To set or change it, create a\nworkflow with a `whatsapp_inbound` trigger node for this number and\npublish it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/settings",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get WhatsApp number settings",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWorkflow",
        "description": "Get a workflow. Get one workflow with its draft, status and `revision`.\n\nCall it before every edit to get the current `revision`. Use\n`view=structure` to see nodes and edges without config on a large workflow.\nSecrets read back as `********`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "view": {
                    "default": "full",
                    "enum": [
                        "structure",
                        "full"
                    ],
                    "type": "string",
                    "description": "`structure` leaves node `config` out."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflows/{workflow_id}",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [
            "view"
        ],
        "header_params": [],
        "annotations": {
            "title": "Get workflow",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWorkflowExecution",
        "description": "Get a workflow run. Get one workflow run with the result of each step.\n\nUse it to read the outcome of `testWorkflow`. The run is finished when\n`state` is `completed`, `failed` or `cancelled`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "execution_id": {
                    "type": "integer",
                    "description": "The `execution_id` from `testWorkflow` or `listWorkflowExecutions`."
                }
            },
            "required": [
                "execution_id",
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflows/{workflow_id}/executions/{execution_id}",
        "path_params": [
            "workflow_id",
            "execution_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Get workflow run",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "getWorkflowNodeType",
        "description": "Get a workflow node type. Get the settings one node type reads.\n\nCall it before you add or edit a node. Its `fields` are the keys of the\nnode's `config`. Use `detail=full` only when you need help text and\nexamples.",
        "input_schema": {
            "type": "object",
            "properties": {
                "node_type": {
                    "type": "string",
                    "description": "A node type from `listWorkflowNodeTypes`, such as `whatsapp`."
                },
                "detail": {
                    "default": "minimal",
                    "enum": [
                        "minimal",
                        "full"
                    ],
                    "type": "string",
                    "description": "`full` adds descriptions, examples and `output_example`."
                }
            },
            "required": [
                "node_type"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflow-node-types/{node_type}",
        "path_params": [
            "node_type"
        ],
        "query_params": [
            "detail"
        ],
        "header_params": [],
        "annotations": {
            "title": "Get workflow node type",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "liftWhatsappOptOut",
        "description": "Lift a block. Lift a block you added, or a marketing block made in WhatsApp.\n\nThe entry stays in the list with `active: false`. You cannot lift a\ncustomer's own STOP over the API. The customer must lift it in WhatsApp or\nmessage you again.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "opt_out_id": {
                    "type": "integer",
                    "description": "Id of an active opt-out entry, from `listWhatsappOptOuts`. An id an\nopt-out had before December 2026 (`previous_id`) is accepted too.\n"
                }
            },
            "required": [
                "number_id",
                "opt_out_id"
            ],
            "additionalProperties": true
        },
        "method": "DELETE",
        "path": "/whatsapp/numbers/{number_id}/opt_outs/{opt_out_id}",
        "path_params": [
            "number_id",
            "opt_out_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Lift WhatsApp opt-out",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "listAgentIntegrations",
        "description": "List an agent's integrations. List the integrations attached to the agent. Stored credentials read `********`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents/{agent_id}/integrations",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List agent integrations",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listAgentVersions",
        "description": "List agent versions. List an agent's saved versions, newest first. Includes manual (named) versions and system backups taken before a restore. Nothing is saved automatically.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "pageno": {
                    "default": 1,
                    "type": "integer",
                    "description": "Page number for pagination."
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Number of items per page (max 150)."
                },
                "search": {
                    "type": "string",
                    "description": "Filter versions whose name matches this substring (case-insensitive)."
                },
                "kind": {
                    "enum": [
                        "manual",
                        "system"
                    ],
                    "type": "string",
                    "description": "Filter versions by kind."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents/{agent_id}/versions",
        "path_params": [
            "agent_id"
        ],
        "query_params": [
            "pageno",
            "pagesize",
            "search",
            "kind"
        ],
        "header_params": [],
        "annotations": {
            "title": "List agent versions",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listAgents",
        "description": "List agents. Retrieve all agents for the authenticated user with pagination support.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "type": "integer",
                    "description": "Page number for pagination."
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Number of items per page (max 150)."
                },
                "name": {
                    "type": "string",
                    "description": "Filter agents whose name matches this substring (case-insensitive)."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize",
            "name"
        ],
        "header_params": [],
        "annotations": {
            "title": "List agents",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listBulkCallLines",
        "description": "Bulk call results. List per-contact results for a campaign.\n\nEach row has what happened on the call, the variables you sent, and\n`call.recording_id`.\n\n## Paging\n\nCall with no `cursor`. Then pass back the `next_cursor` you were given until\nit is `null`. Rows come oldest first. `pagesize` defaults to 30 and goes up\nto 150. Cursors are opaque, so never build one. No contact is skipped or\nreturned twice, even while the campaign dials.\n\n```\ncursor = None\nwhile True:\n    page = GET /lines?pagesize=150&cursor={cursor}\n    handle(page[\"records\"])\n    cursor = page[\"next_cursor\"]\n    if not cursor: break\n```\n\n## Transcripts are not in the row\n\nTranscripts reach 212 KB, so rows carry only `call.recording_id`. Fetch the\ntranscript from `GET /calls/logs/{recording_id}`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from your previous response. Omit it on the first\nrequest. Opaque: pass it back unchanged.\n"
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Rows per page. Above 150 the request is refused."
                },
                "call_status": {
                    "enum": [
                        "Pending",
                        "In Progress",
                        "completed",
                        "voicemail_detected",
                        "no-answer",
                        "busy",
                        "Failed",
                        "Skipped",
                        "retry_scheduled",
                        "cancelled"
                    ],
                    "type": "string",
                    "description": "Return only contacts in this state."
                },
                "interaction_status": {
                    "type": "string",
                    "description": "Return only contacts with this interaction outcome."
                },
                "search": {
                    "type": "string",
                    "description": "An exact phone number, matched against the contact's number and the\nnumber that called it. Not a substring search.\n"
                },
                "include_total": {
                    "default": false,
                    "type": "boolean",
                    "description": "Add `total_records` to the response. It costs a count over the whole\nfiltered campaign, so it is off unless you ask. Ask for it once to\nfill a header, not on every page of a walk.\n"
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/bulk_call/{bulk_call_id}/lines",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [
            "cursor",
            "pagesize",
            "call_status",
            "interaction_status",
            "search",
            "include_total"
        ],
        "header_params": [],
        "annotations": {
            "title": "List campaign call results",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listBulkCallNumbers",
        "description": "List rotation pool. The campaign's number pool, and which number is dialing right now.\n\n`calls_this_cycle` is what `fixed_count` rotation compares against, so\nit is the field to watch for the next rotation. `calls_dispatched` is\nthe number's lifetime total across every cycle.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/bulk_call/{bulk_call_id}/numbers",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List campaign rotation pool",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listCalendlyEventTypes",
        "description": "List Calendly event types. The active event types of a Calendly integration's account, read live from\nCalendly: name, length, booking link and the questions Calendly asks the\ninvitee. `current_event_type_uri` is the one the agent books today. To book\nanother, pass its `uri` to Update Calendly integration.",
        "input_schema": {
            "type": "object",
            "properties": {
                "integration_id": {
                    "type": "integer",
                    "description": "The Calendly integration's id, from List integrations."
                }
            },
            "required": [
                "integration_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/integrations/{integration_id}/calendly-event-types",
        "path_params": [
            "integration_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List Calendly event types",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listCallLogs",
        "description": "List call logs. Retrieve call logs with pagination and optional filtering.\n\nWith `summary=day`, returns per-day counts for one agent instead of\ncall rows: how calls were started, how many were dialed with their own\npost-call actions, what each delivery channel did, how fast the agent\nreplied, and how many calls had words ignored, a cut-off or a fallback.\nThe same reply and call numbers come per agent version. Use it to\ncompare a good day or version with a bad one before reading single calls.\n`agentid`, `date_from` and `date_to` are required, for at most 31 days\nand 20,000 calls. A range that is too large or too slow returns `400`\nasking for fewer days. One summary runs per account at a time: a\nsecond one returns `429` with `Retry-After`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "type": "integer",
                    "description": "Page number for pagination."
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Number of items per page."
                },
                "agentid": {
                    "type": "integer",
                    "description": "Filter by agent ID."
                },
                "call_status": {
                    "enum": [
                        "completed",
                        "busy",
                        "failed",
                        "no-answer"
                    ],
                    "type": "string",
                    "description": "Filter by call outcome."
                },
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Filter by bulk-call campaign ID. Takes one ID."
                },
                "date_from": {
                    "example": "2026-10-01",
                    "format": "date",
                    "type": "string",
                    "description": "Only calls on or after this day (`YYYY-MM-DD`), in your account's time zone."
                },
                "date_to": {
                    "example": "2026-10-07",
                    "format": "date",
                    "type": "string",
                    "description": "Only calls on or before this day (`YYYY-MM-DD`), in your account's time zone. Can't be before `date_from`."
                },
                "to_number": {
                    "example": "+15551234567",
                    "type": "string",
                    "description": "Only calls to this phone number. Digits with an optional leading `+`; part of a number matches too, so `5551234567` also finds `+15551234567`."
                },
                "from_number": {
                    "example": "+15551234567",
                    "type": "string",
                    "description": "Only calls from this phone number. Same format as `to_number`."
                },
                "call_direction": {
                    "enum": [
                        "inbound",
                        "outbound"
                    ],
                    "type": "string",
                    "description": "Only inbound or only outbound calls."
                },
                "channel_type": {
                    "enum": [
                        "Call",
                        "Chat",
                        "Web Call",
                        "Simulation Call",
                        "Widget-Chat",
                        "Widget-Call",
                        "WhatsApp",
                        "SMS",
                        "Email",
                        "MCP-Test",
                        "API-Chat"
                    ],
                    "type": "string",
                    "description": "One channel only."
                },
                "min_duration": {
                    "minimum": 0,
                    "type": "integer",
                    "description": "At least this many seconds long."
                },
                "max_duration": {
                    "minimum": 0,
                    "type": "integer",
                    "description": "At most this many seconds long."
                },
                "transferred": {
                    "type": "boolean",
                    "description": "Transferred calls only, or untransferred only."
                },
                "summary": {
                    "enum": [
                        "day"
                    ],
                    "type": "string",
                    "description": "Set to `day` for per-day counts for one agent instead of call rows. Needs `agentid`, `date_from` and `date_to` (at most 31 days and 20,000 calls). Other filters and pagination don't apply."
                },
                "include_details": {
                    "default": true,
                    "type": "boolean",
                    "description": "Set to `false` for a lighter list. Each row then leaves out\n`call_conversation`, `sentiment_analysis_details`, `llm_prompt`,\n`voice_insides`, `custom_variables` and `metadata`. Fetch those for\none call with Get call log.\n"
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/calls/logs",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize",
            "agentid",
            "call_status",
            "bulk_call_id",
            "date_from",
            "date_to",
            "to_number",
            "from_number",
            "call_direction",
            "channel_type",
            "min_duration",
            "max_duration",
            "transferred",
            "summary",
            "include_details"
        ],
        "header_params": [],
        "annotations": {
            "title": "List call logs",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listClonedVoices",
        "description": "List cloned voices. List your cloned voices, oldest first, one cursor page at a time.\n\nCall it with no `cursor`. Then pass back each `next_cursor` until it is\n`null`.\n\nWhen a voice is `ready`, put its `voice_id` in an agent's `voice.voice_id`\nwith `voice.provider: cartesia`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "type": "integer",
                    "description": "Rows per page. Above 100 the request is refused."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from your previous response. Omit it on the first\nrequest. Opaque: pass it back unchanged.\n"
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/voices",
        "path_params": [],
        "query_params": [
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List cloned voices",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listIntegrations",
        "description": "List integrations. List your workspace integrations, with each one's `id` and\n`integration_type`.\n\nStored credentials (tokens, secrets, passwords, API keys, and the values of\na custom API's headers and parameters) are never returned. They read\n`********`. When you create an integration, send the real values: `********`\nis refused. Accounts that sign in with OAuth (Google Sheets, Slack, HubSpot,\nSalesforce, Zoho Bigin) are connected in the dashboard.\n\nWithout parameters it returns every integration, oldest first, with all\nfields. To find one in a long list, filter by `integration_type` or\n`name`, pass `order=newest` to see the latest connected first, page with\n`pageno` and `pagesize`, and pass `response_format=concise` to get only\n`id`, `name`, `integration_type`, `user_name` and `organization_id`. Then\nread the one you picked with Get an integration.",
        "input_schema": {
            "type": "object",
            "properties": {
                "integration_type": {
                    "type": "string",
                    "description": "Only integrations of this type, such as `calendly`, `google_sheets` or `custom_api`."
                },
                "name": {
                    "type": "string",
                    "description": "Only integrations whose name contains this text, in any case."
                },
                "order": {
                    "default": "oldest",
                    "enum": [
                        "oldest",
                        "newest"
                    ],
                    "type": "string",
                    "description": "`oldest` (the default) or `newest` first."
                },
                "pageno": {
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page number, from 1. Without `pageno` or `pagesize`, every match is returned."
                },
                "pagesize": {
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page, 1 to 150. 50 when only `pageno` is sent."
                },
                "response_format": {
                    "default": "detailed",
                    "enum": [
                        "detailed",
                        "concise"
                    ],
                    "type": "string",
                    "description": "`detailed` (the default) returns every field; `concise` returns only `id`, `name`, `integration_type`, `user_name` and `organization_id`."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/integrations",
        "path_params": [],
        "query_params": [
            "integration_type",
            "name",
            "order",
            "pageno",
            "pagesize",
            "response_format"
        ],
        "header_params": [],
        "annotations": {
            "title": "List integrations",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listKnowledgeBaseFiles",
        "description": "List knowledge base files. List all knowledge-base files for the authenticated user.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/knowledge_base/list",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List knowledge base files",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listMemoryCallers",
        "description": "List remembered callers. The people your agents remember, 50 at a time, with which memory pools\nremember each one. Read one with `getMemoryCaller`. Needs caller memory on\nyour plan and the Caller memory role.",
        "input_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Part of a phone number or email address."
                },
                "conflicts": {
                    "enum": [
                        "true"
                    ],
                    "type": "string",
                    "description": "`true` lists only callers whose number and email point at different people."
                },
                "offset": {
                    "default": 0,
                    "maximum": 10000,
                    "minimum": 0,
                    "type": "integer",
                    "description": "How many callers to skip."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/caller_memory/callers",
        "path_params": [],
        "query_params": [
            "q",
            "conflicts",
            "offset"
        ],
        "header_params": [],
        "annotations": {
            "title": "List remembered callers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listPayments",
        "description": "List payments. The payments you made, newest first: balance top-ups and subscription\npayments, what each was for, the amount and currency, its status, the\nsubscription period, and why a failed one was refused.\n\nUse it to answer \"did my payment go through?\" or \"why was my card\ndeclined?\". It lists the payments the API key's user made, as the\nbilling page shows them. Card details are never included.\n\nThe API key's user needs Billing access in your organization.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "maximum": 10000,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page number."
                },
                "pagesize": {
                    "default": 50,
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Payments per page."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/account/payments",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize"
        ],
        "header_params": [],
        "annotations": {
            "title": "List payments",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listPhoneNumbers",
        "description": "List phone numbers. Retrieve the phone numbers on your account, whether you bought them\nfrom the OmniDimension number shop or imported your own.\n\nEach number has `channels`: `voice`, `whatsapp` or both. Numbers\nconnected only for WhatsApp are left out unless you pass\n`include_whatsapp_only=true`. Ids are shared with List WhatsApp\nnumbers: the same number has the same id in both lists.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "type": "integer",
                    "description": "Page number for pagination."
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "type": "integer",
                    "description": "Items per page (max 150)."
                },
                "include_whatsapp_only": {
                    "default": false,
                    "type": "boolean",
                    "description": "`true` also lists numbers connected only for WhatsApp. Default `false`."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/phone_number/list",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize",
            "include_whatsapp_only"
        ],
        "header_params": [],
        "annotations": {
            "title": "List phone numbers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listPostCallActions",
        "description": "List post-call actions. List every post-call action on the agent, each with its own `id`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/agents/{agent_id}/post-call-actions",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List post-call actions",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listProviders",
        "description": "List the LLM, speech-to-text or text-to-speech providers your organization can use, or all of them with their voices. `phone_numbers` lists who you can import a phone number from, with the details each one needs.\n\nSet `type` to pick what to do.\n\n`llm`: List LLM providers. Retrieve all available Large Language Model providers.\n\n`stt`: List STT providers. Retrieve all Speech-to-Text providers.\n\n`tts`: List TTS providers. Retrieve all Text-to-Speech providers.\n\n`phone_numbers`: List phone number providers. Every provider you can import a number from, with the fields each one\nneeds, where to find them, and the setup to do first. Send those fields\nto `POST /phone_number/import` in an object with the provider's name.\n\n`all`: List all providers. Comprehensive response with services and voices in one payload.",
        "input_schema": {
            "type": "object",
            "properties": {
                "type": {
                    "type": "string",
                    "enum": [
                        "llm",
                        "stt",
                        "tts",
                        "phone_numbers",
                        "all"
                    ],
                    "description": "What to do: llm, stt, tts, phone_numbers, all."
                }
            },
            "required": [
                "type"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "List providers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        },
        "field": "type",
        "actions": {
            "llm": {
                "operation": "listLLMProviders",
                "method": "GET",
                "path": "/providers/llms",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [],
                "required": [],
                "sends_field": false
            },
            "stt": {
                "operation": "listSTTProviders",
                "method": "GET",
                "path": "/providers/stt",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [],
                "required": [],
                "sends_field": false
            },
            "tts": {
                "operation": "listTTSProviders",
                "method": "GET",
                "path": "/providers/tts",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [],
                "required": [],
                "sends_field": false
            },
            "phone_numbers": {
                "operation": "listPhoneNumberProviders",
                "method": "GET",
                "path": "/providers/phone_numbers",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [],
                "required": [],
                "sends_field": false
            },
            "all": {
                "operation": "listAllProviders",
                "method": "GET",
                "path": "/providers/all",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [],
                "required": [],
                "sends_field": false
            }
        }
    },
    {
        "name": "listReleasedPhoneNumbers",
        "description": "List released phone numbers. Phone numbers your organization lost in the last days, newest first,\nand why: the renewal failed because your balance did not cover it,\nauto renew was off when the paid period ended, or it was released on\nrequest. Use it when a number is missing from List phone numbers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "days": {
                    "default": 90,
                    "maximum": 90,
                    "minimum": 1,
                    "type": "integer",
                    "description": "How many days back to look."
                },
                "pageno": {
                    "default": 1,
                    "maximum": 10000,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page number."
                },
                "pagesize": {
                    "default": 50,
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Numbers per page."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/phone_number/released",
        "path_params": [],
        "query_params": [
            "days",
            "pageno",
            "pagesize"
        ],
        "header_params": [],
        "annotations": {
            "title": "List released phone numbers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listSupportCases",
        "description": "List support cases. The support cases you filed, newest first, as your ticket page lists\nthem: case number, title, type, status, when it was created and\nresolved, and when the last public message was posted. Read one\ncase's messages with Get support case.\n\nCases belong to the person who filed them, so you see your own cases,\nnot your colleagues'. There is no `user_id` parameter: sending one\nreturns `400`, and a reseller reads a client's cases with the client's\nown API key. A white-label account gets an empty list.",
        "input_schema": {
            "type": "object",
            "properties": {
                "pageno": {
                    "default": 1,
                    "maximum": 10000,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page number."
                },
                "pagesize": {
                    "default": 30,
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Cases per page."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/support/cases",
        "path_params": [],
        "query_params": [
            "pageno",
            "pagesize"
        ],
        "header_params": [],
        "annotations": {
            "title": "List support cases",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listVoices",
        "description": "List voices. List the voices your organization can use, with filters and pagination.\n\nUse `provider=featured` for OmniDimension voices in the order the dashboard\nshows them.\n\nOmit `provider` to search every voice your organization can use. To see\nwhich providers your organization has enabled, call `listProviders` with `type` `tts`.\n\nEach voice keeps its own `service`: save it as the agent's voice provider. An\nunknown provider, or one your organization cannot use, returns a 400 whose\nmessage lists the providers you can use. Cartesia supports filtering by name,\nlanguage, accent and gender. Other providers support pagination only.",
        "input_schema": {
            "type": "object",
            "properties": {
                "provider": {
                    "enum": [
                        "featured",
                        "cartesia",
                        "deepgram",
                        "google",
                        "rime",
                        "playht",
                        "hume",
                        "inworld",
                        "sarvam",
                        "smallest"
                    ],
                    "example": "featured",
                    "type": "string",
                    "description": "Provider to list voices from. Omit to list every voice your organization can use.\n`featured` lists OmniDimension voices. A provider your organization cannot use\nreturns a 400; `listTTSProviders` shows the enabled ones.\n"
                },
                "search": {
                    "type": "string",
                    "description": "Substring match against voice name or description. Cartesia only."
                },
                "language": {
                    "type": "string",
                    "description": "ISO language code (e.g. `en`, `hi`, `es`). Cartesia only."
                },
                "accent": {
                    "type": "string",
                    "description": "Accent label (e.g. `american`, `british`). Cartesia only."
                },
                "gender": {
                    "enum": [
                        "male",
                        "female"
                    ],
                    "type": "string",
                    "description": "Filter voices by gender. Cartesia only."
                },
                "page": {
                    "default": 1,
                    "type": "integer",
                    "description": "1-indexed page number."
                },
                "page_size": {
                    "default": 30,
                    "maximum": 100,
                    "type": "integer",
                    "description": "Voices per page. Capped at 100."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/providers/voices",
        "path_params": [],
        "query_params": [
            "provider",
            "search",
            "language",
            "accent",
            "gender",
            "page",
            "page_size"
        ],
        "header_params": [],
        "annotations": {
            "title": "List voices",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappBlockedContacts",
        "description": "List blocked contacts. Contacts blocked on WhatsApp for this number. A blocked contact cannot\nmessage the number, and the number cannot message them. Meta Cloud\nnumbers only.\n\nThis is WhatsApp's own block, not an opt-out. An opt-out\n(`listWhatsappOptOuts`) only stops messages you start.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/blocked",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "List blocked WhatsApp contacts",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappCampaignContacts",
        "description": "List campaign contacts. List per-contact status for a campaign, oldest first.\n\nA contact that read the message and then replied STOP counts as read and\nopted out.",
        "input_schema": {
            "type": "object",
            "properties": {
                "campaign_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp campaign, from `listWhatsappCampaigns`."
                },
                "status": {
                    "enum": [
                        "pending",
                        "sent",
                        "delivered",
                        "read",
                        "replied",
                        "failed",
                        "skipped",
                        "opted_out"
                    ],
                    "type": "string",
                    "description": "Show only contacts in this state."
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page."
                }
            },
            "required": [
                "campaign_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/campaigns/{campaign_id}/contacts",
        "path_params": [
            "campaign_id"
        ],
        "query_params": [
            "status",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp campaign contacts",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappCampaigns",
        "description": "List campaigns. Your WhatsApp campaigns, oldest first. Filter by status or by number.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "enum": [
                        "draft",
                        "scheduled",
                        "in_progress",
                        "paused",
                        "completed",
                        "failed",
                        "cancelled"
                    ],
                    "type": "string",
                    "description": "Show only campaigns in this state."
                },
                "phone_number_id": {
                    "type": "integer",
                    "description": "Show only campaigns on this number."
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/campaigns",
        "path_params": [],
        "query_params": [
            "status",
            "phone_number_id",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp campaigns",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappConversations",
        "description": "List conversations. List a number's inbox, newest activity first.\n\nThere are no event webhooks, so poll with `updated_since` to learn about new\nmessages. Page with `cursor`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "filter": {
                    "default": "all",
                    "enum": [
                        "all",
                        "unread",
                        "needs_person",
                        "agent",
                        "failed",
                        "window_closed",
                        "campaign_replies"
                    ],
                    "type": "string",
                    "description": "`needs_person` is a person-owned or paused conversation. `window_closed` is one you can only reach with a template."
                },
                "q": {
                    "maxLength": 200,
                    "type": "string",
                    "description": "Search the customer's name, phone number and message text."
                },
                "updated_since": {
                    "type": "string",
                    "description": "An ISO 8601 date and time, such as `2026-10-01T09:00:00+00:00`. Returns\nconversations with a change at or after it. No offset means UTC.\n"
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page."
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/conversations",
        "path_params": [
            "number_id"
        ],
        "query_params": [
            "filter",
            "q",
            "updated_since",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp conversations",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappMessages",
        "description": "List messages. List one conversation's messages, newest first.\n\nPoll forward with `after`, the id of the newest message you have, to get\nonly new ones. Page back through history with `cursor`. Do not pass both.",
        "input_schema": {
            "type": "object",
            "properties": {
                "conversation_id": {
                    "type": "string",
                    "description": "The conversation to read."
                },
                "after": {
                    "type": "integer",
                    "description": "Return messages newer than this message id. `next_cursor` is null in this mode."
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page. Do not combine it with `after`."
                }
            },
            "required": [
                "conversation_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/messages",
        "path_params": [],
        "query_params": [
            "conversation_id",
            "after",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp messages",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappNumbers",
        "description": "List WhatsApp numbers. List the WhatsApp numbers your API key can see.\n\nNumbers come oldest first, and archived ones are left out. Use it to find a\nnumber id for the other routes. Each number carries `capabilities`, which\nsays what it can send.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page. Omit it on the first request and pass it back unchanged."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers",
        "path_params": [],
        "query_params": [
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp numbers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappOptOuts",
        "description": "List opt-outs. Who opted out of messages from this number, oldest first. By default it\nlists active opt-outs only.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "active": {
                    "default": "true",
                    "oneOf": [
                        {
                            "type": "boolean"
                        },
                        {
                            "enum": [
                                "true",
                                "false",
                                "all"
                            ],
                            "type": "string"
                        }
                    ],
                    "description": "`true` for active only, `false` for lifted only, `all` for both.",
                    "type": [
                        "boolean",
                        "string"
                    ]
                },
                "customer": {
                    "type": "string",
                    "description": "Find one customer by any spelling of their number."
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page."
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/opt_outs",
        "path_params": [
            "number_id"
        ],
        "query_params": [
            "active",
            "customer",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp opt-outs",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWhatsappTemplates",
        "description": "List templates. List the number's message templates, as last synced, oldest first.\n\nPass `status=approved` to see exactly the templates a send accepts. If a\ntemplate you expect is missing, run `syncWhatsappTemplates` first.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "status": {
                    "type": "string",
                    "description": "Show only templates with this review status, such as `approved`,\n`pending` or `rejected`. Lower-case; omit it for all.\n"
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page."
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/whatsapp/numbers/{number_id}/templates",
        "path_params": [
            "number_id"
        ],
        "query_params": [
            "status",
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List WhatsApp templates",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWorkflowExecutions",
        "description": "List workflow runs. List recent runs of a workflow, newest first, with the step that failed.\n\nUse it to find the run behind \"my workflow didn't run after the call\":\nfilter by `state=failed`, or by the `call_sid` of the call that should\nhave started it. Read one run's steps with `getWorkflowExecution`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "state": {
                    "enum": [
                        "running",
                        "waiting",
                        "completed",
                        "failed",
                        "cancelled"
                    ],
                    "type": "string",
                    "description": "Only runs in this state."
                },
                "call_sid": {
                    "type": "string",
                    "description": "Only runs started by this call."
                },
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "How many runs to return."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflows/{workflow_id}/executions",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [
            "state",
            "call_sid",
            "limit"
        ],
        "header_params": [],
        "annotations": {
            "title": "List workflow runs",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWorkflowFieldOptions",
        "description": "List choices for a node field. List the choices for one `ref` field of a node type.\n\nExamples are the phone numbers, agents or integrations in your account. Call\nit for every `ref` field and never guess an id. If it returns `400\nno_options`, the field is not a list choice, so ask the user for the value.",
        "input_schema": {
            "type": "object",
            "properties": {
                "node_type": {
                    "type": "string",
                    "description": "A node type from `listWorkflowNodeTypes`, such as `whatsapp`."
                },
                "field": {
                    "type": "string",
                    "description": "A field name from `getWorkflowNodeType`."
                },
                "depends": {
                    "type": "integer",
                    "description": "The value of the field this one depends on (`depends_on` in the node type), such as the chosen phone number id."
                }
            },
            "required": [
                "field",
                "node_type"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflow-node-types/{node_type}/options/{field}",
        "path_params": [
            "node_type",
            "field"
        ],
        "query_params": [
            "depends"
        ],
        "header_params": [],
        "annotations": {
            "title": "List choices for a workflow field",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWorkflowNodeTypes",
        "description": "List workflow node types. Search the node types a workflow can use.\n\nExamples are `whatsapp`, `voice_ai` and `conditional`. Call it first when\nyou do not know which node to add. Then call `getWorkflowNodeType` for one\ntype's settings.",
        "input_schema": {
            "type": "object",
            "properties": {
                "q": {
                    "type": "string",
                    "description": "Words to match against the type, label and description, such as `whatsapp`."
                },
                "category": {
                    "enum": [
                        "triggers",
                        "messaging",
                        "calls",
                        "flow",
                        "ai",
                        "crm",
                        "integrations"
                    ],
                    "type": "string",
                    "description": "Only types in this category."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflow-node-types",
        "path_params": [],
        "query_params": [
            "q",
            "category"
        ],
        "header_params": [],
        "annotations": {
            "title": "List workflow node types",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "listWorkflows",
        "description": "List workflows. List your workflows, oldest first, one cursor page at a time.\n\nUse it to find a workflow id. Pass back `next_cursor` until it is `null`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "default": 20,
                    "maximum": 100,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Rows per page."
                },
                "cursor": {
                    "type": "string",
                    "description": "The `next_cursor` from the previous page. Omit it on the first request. Pass it back unchanged."
                }
            },
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/workflows",
        "path_params": [],
        "query_params": [
            "limit",
            "cursor"
        ],
        "header_params": [],
        "annotations": {
            "title": "List workflows",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "phoneNumberAgentActions",
        "description": "Attach a phone number to an agent, or detach it from its agent.\n\nSet `action` to pick what to do.\n\n`attach`: Attach phone number to agent. Attach a phone number to an existing agent.\n\nA number can have two agents. The inbound agent answers calls to the\nnumber, and SMS and WhatsApp replies use it too. The outbound agent runs\na bulk call from the number that names no `bot_id`; leave it unset and such\na bulk call uses the inbound agent. A bulk call that names its agent can use\nany of your numbers. The outbound agent's API calls that name no\n`from_number_id` also go out from this number, to numbers with its country code.\nPick which one to set with `direction`; without it, the call sets the\ninbound agent.\n\nWithout `user_id`, use any number and agent your key can manage. With\n`user_id`, both must belong to that client.\n\n`detach`: Detach phone number. Detach a phone number from its agents: both the inbound and the outbound\nagent are removed.\n\nWithout `user_id`, use any number your key can manage. With `user_id`, the\nnumber must belong to that client.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "attach",
                        "detach"
                    ],
                    "description": "What to do: attach, detach."
                },
                "phone_number_id": {
                    "description": "ID of the phone number to attach.",
                    "example": 23,
                    "type": "integer"
                },
                "agent_id": {
                    "description": "Only for `attach`. ID of the agent to attach the phone number to.",
                    "example": 158910,
                    "type": "integer"
                },
                "direction": {
                    "default": "inbound",
                    "description": "Only for `attach`. Which agent to set. `inbound` answers calls to the number.\n`outbound` is the agent a bulk call created on this number\nwithout a `bot_id` uses.",
                    "enum": [
                        "inbound",
                        "outbound"
                    ],
                    "example": "outbound",
                    "type": "string"
                }
            },
            "required": [
                "action",
                "phone_number_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Attach or detach phone number",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "field": "action",
        "actions": {
            "attach": {
                "operation": "attachPhoneNumber",
                "method": "POST",
                "path": "/phone_number/attach",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "phone_number_id",
                    "agent_id",
                    "direction"
                ],
                "required": [
                    "agent_id",
                    "phone_number_id"
                ],
                "sends_field": false
            },
            "detach": {
                "operation": "detachPhoneNumber",
                "method": "POST",
                "path": "/phone_number/detach",
                "path_params": [],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "phone_number_id"
                ],
                "required": [
                    "phone_number_id"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "publishWorkflow",
        "description": "Publish a workflow. Make the draft the live version.\n\nReal events then run it, unless the workflow is paused. Publish is refused\nwhile the draft has errors, so run `validateWorkflow` first. Ask the user\nbefore you publish.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/publish",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Publish workflow",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "purchasePhoneNumber",
        "description": "Purchase a phone number. Buy a phone number from the OmniDimension number shop.\n\nThe monthly rental comes out of your wallet. The number is added to your\naccount, ready to attach to an agent.",
        "input_schema": {
            "type": "object",
            "properties": {
                "Idempotency-Key": {
                    "type": "string",
                    "description": "Your own unique key for this purchase, for example a\nfresh UUID. Strongly recommended: it is what makes a\nretry safe.\n"
                },
                "region": {
                    "description": "Region the number belongs to.",
                    "enum": [
                        "IN",
                        "US"
                    ],
                    "type": "string"
                },
                "phone_number": {
                    "description": "The number to buy, as returned by the search operation.",
                    "example": "+15551234567",
                    "type": "string"
                },
                "carrier": {
                    "description": "The carrier to buy from: pass the `carrier` the search\nresponse named, so you buy from the inventory you searched.\nRequired where the region has more than one carrier;\nomitting it there returns `409 carrier_required`.\n",
                    "example": "carrier-1",
                    "type": "string"
                }
            },
            "required": [
                "carrier",
                "phone_number",
                "region"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/phone_number/purchase",
        "path_params": [],
        "query_params": [],
        "header_params": [
            "Idempotency-Key"
        ],
        "annotations": {
            "title": "Buy phone number",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "regenerateClonedVoiceSample",
        "description": "Regenerate a cloned voice sample. Regenerate the sample audio for a `ready` voice.",
        "input_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "integer",
                    "description": "Id of the cloned voice."
                }
            },
            "required": [
                "voice_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/voices/{voice_id}/sample",
        "path_params": [
            "voice_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Regenerate cloned voice sample",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "releasePhoneNumber",
        "description": "Release a phone number. Release a phone number and stop its rental.\n\nIt is not charged at the next renewal. Only a number currently allocated to\nthe account can be released.",
        "input_schema": {
            "type": "object",
            "properties": {
                "phone_number": {
                    "description": "The number to release.",
                    "example": "+15551234567",
                    "type": "string"
                }
            },
            "required": [
                "phone_number"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/phone_number/release",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Release phone number",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "retryBulkCall",
        "description": "Retry contacts that did not connect. Re-queue contacts that did not connect, without a new campaign.\n\nUse it after a campaign finishes with more no-answers than expected, or when\nthe cause was on your side. Retried contacts keep their original variables.\n\nThe retry is refused in these cases:\n\n- The status is not `completed`. The error is `Cannot retry calls. Current status: <status>`.\n- Auto retry is on and some contacts are still `Pending` or `In Progress`. The error is `Cannot retry while calls are still in progress and auto retry is enabled`.\n- A value in `failure_reasons` is not an allowed status. The error is `Invalid failure reason(s)` and lists the allowed values.\n- No contact matches. The error is `No failed calls found to retry matching criteria`.\n\nEach contact is retried from its latest call only. With\n`skip_known_invalid_numbers` on, contacts whose last call ended with the\ncarrier saying the number does not exist are skipped. Connected calls with\nno conversation are not retried.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "dry_run": {
                    "default": false,
                    "description": "`true` dials nothing and returns the counts (`total`, `failed`, `no_conversation`, `by_status`).",
                    "type": "boolean"
                },
                "retry_strategy": {
                    "default": "all",
                    "description": "Which contacts to re-queue. `all` takes everything that did\nnot connect. `specific` re-queues only the statuses listed\nin `failure_reasons`.\n",
                    "type": "string"
                },
                "failure_reasons": {
                    "description": "Statuses to re-queue. Read only when `retry_strategy` is\n`specific`; for example `no-answer` and `busy`. Ignored when\n`retry_strategy` is `all`.\n",
                    "items": {
                        "enum": [
                            "failed",
                            "Failed",
                            "no-answer",
                            "No Answer",
                            "busy",
                            "Busy",
                            "cancelled",
                            "canceled",
                            "voicemail_detected"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/calls/bulk_call/{bulk_call_id}/manual_retry",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Retry unconnected contacts",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "searchPhoneNumbers",
        "description": "Search available phone numbers. Search the OmniDimension number shop for numbers you can buy in a region.\n\nPrice and validity are flat per region. Every result shows the same\n`monthly_rental_usd` and `validity_days`, and a purchase charges exactly\nthat.\n\nA region can have several carriers, each with different number series. Pass\nthe `carrier` you want. The response names the carrier its results came\nfrom, and a purchase must pass that carrier.",
        "input_schema": {
            "type": "object",
            "properties": {
                "region": {
                    "enum": [
                        "IN",
                        "US"
                    ],
                    "type": "string",
                    "description": "Region to search in. `IN` and `US` both serve numbers. Which\nregions answer is configuration, so a region with no carrier\nenabled returns `404 not_available` rather than an empty list.\n"
                },
                "carrier": {
                    "type": "string",
                    "description": "Which carrier's stock to search: carriers in a region do not sell\nthe same numbers. Required where a region has more than one\ncarrier; omitting it there returns `409 carrier_required` naming\nthe region's carriers and what each one stocks.\n"
                },
                "pattern": {
                    "type": "string",
                    "description": "Digits or prefix to match within the number."
                },
                "page": {
                    "default": 1,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Page of results to return."
                },
                "limit": {
                    "default": 20,
                    "maximum": 150,
                    "minimum": 1,
                    "type": "integer",
                    "description": "Results per page."
                }
            },
            "required": [
                "region"
            ],
            "additionalProperties": true
        },
        "method": "GET",
        "path": "/phone_number/search",
        "path_params": [],
        "query_params": [
            "region",
            "carrier",
            "pattern",
            "page",
            "limit"
        ],
        "header_params": [],
        "annotations": {
            "title": "Search available phone numbers",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "sendChatMessage",
        "description": "Send chat message. Send one message as the customer and get the agent's reply, plus the\ntools it called on this turn with their arguments and results.\n\nThe agent can close the chat itself, as on a call: with its end call\ntool (`end_call`) when the conversation is done, or its transfer tool\n(`transfer_call`) when the customer must go to a person, in which case\nit tells them the number. The response then has `status: ended`,\n`ended_by`, `transferred_to` and the whole `transcript`. The chat is\nalready saved: show the reply and stop. Both tools follow the agent's\nown end call and transfer settings.\n\nIn a test chat, `tool_results` here applies to this turn only, on top\nof the ones set when the session was created; use it to make a tool\nfail on one turn. A live chat refuses `tool_results`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "session_id": {
                    "type": "integer",
                    "description": "The `session_id` from Create chat session."
                },
                "message": {
                    "description": "What the caller says.",
                    "example": "Can I book a cleaning for tomorrow at 10?",
                    "type": "string"
                },
                "tool_results": {
                    "additionalProperties": true,
                    "description": "Test chats only. What each of the agent's tools returns, keyed by\ntool name. The agent sees the value as the tool's result. Script a\nfailure as `{\"status\": \"error\", \"error\": \"<short_code>\"}`. A tool you\nleave out returns `{\"status\": \"ok\", \"data\": {}}`.\n",
                    "example": {
                        "book_appointment": {
                            "error": "calendar_unavailable",
                            "status": "error"
                        },
                        "lookup_order": {
                            "data": {
                                "state": "shipped"
                            },
                            "status": "ok"
                        }
                    },
                    "type": "object"
                }
            },
            "required": [
                "message",
                "session_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/chat/sessions/{session_id}/message",
        "path_params": [
            "session_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Send a message in a chat",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "sendWhatsappMessage",
        "description": "Send a message. Send a text, template, image or document message to a customer.\n\nIt goes out from `phone_number_id`. Set `type` and the field that matches\nit.\n\nOutside the 24-hour window, only a template goes through. Text, image and\ndocument sends are refused with `409 window_closed`. A template send works\nany time and can start a new conversation.\n\nA send does not take the conversation over, so the agent keeps answering.\nSet `take_over: true` to stop the agent and answer yourself.\n\n`Idempotency-Key` is required. The same key with the same body replays the first answer instead of sending again.",
        "input_schema": {
            "type": "object",
            "properties": {
                "Idempotency-Key": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "A unique string you choose, up to 255 characters. Required on this\nroute. The same key with the same body replays the first answer for\n24 hours instead of acting twice. A different body with the same key\nanswers `409`.\n"
                },
                "phone_number_id": {
                    "description": "The number to send from.",
                    "type": "integer"
                },
                "to": {
                    "description": "The customer's number in international format, such as `+15551234567`.",
                    "type": "string"
                },
                "type": {
                    "enum": [
                        "text",
                        "template",
                        "image",
                        "document"
                    ],
                    "type": "string"
                },
                "text": {
                    "description": "Required when `type` is `text`.",
                    "maxLength": 4096,
                    "type": "string"
                },
                "template": {
                    "properties": {
                        "id": {
                            "description": "An approved template on this number, from `listWhatsappTemplates`.",
                            "type": "integer"
                        },
                        "params": {
                            "additionalProperties": true,
                            "description": "One value per field in the template's `fields`. Keys are\nthose field keys. String, number or null values.\n",
                            "type": "object"
                        }
                    },
                    "required": [
                        "id"
                    ],
                    "type": "object",
                    "description": "Required when `type` is `template`."
                },
                "media": {
                    "properties": {
                        "media_id": {
                            "description": "The `media_id` from `uploadWhatsappMedia`, uploaded within the last 24 hours.",
                            "type": "string"
                        },
                        "caption": {
                            "maxLength": 1024,
                            "type": "string"
                        }
                    },
                    "required": [
                        "media_id"
                    ],
                    "type": "object",
                    "description": "Required when `type` is `image` or `document`."
                },
                "reply_to": {
                    "description": "A message id in the same conversation to quote. Not allowed with a template.",
                    "type": "integer"
                },
                "take_over": {
                    "default": false,
                    "description": "Stop the agent answering this conversation and let a person run it.",
                    "type": "boolean"
                }
            },
            "required": [
                "Idempotency-Key",
                "phone_number_id",
                "to",
                "type"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/messages",
        "path_params": [],
        "query_params": [],
        "header_params": [
            "Idempotency-Key"
        ],
        "annotations": {
            "title": "Send WhatsApp message",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "setBulkCallConcurrency",
        "description": "Change concurrency. Change how many calls the campaign places at once, even while it runs.\n\nRaise it to finish sooner. Lower it if your team cannot keep up with\ntransfers or fewer calls are answered. The ceiling is your account's\nconcurrency limit.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "concurrent_call_limit": {
                    "description": "Calls to place at once.",
                    "example": 5,
                    "minimum": 1,
                    "type": "integer"
                }
            },
            "required": [
                "bulk_call_id",
                "concurrent_call_limit"
            ],
            "additionalProperties": true
        },
        "method": "PUT",
        "path": "/calls/bulk_call/{bulk_call_id}/concurrency",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Set campaign concurrency",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "setBulkCallDailyTimeControl",
        "description": "Set calling hours. Limit a campaign to a daily calling window in its timezone.\n\nOutside the window the campaign holds, then resumes the next day.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "enable_daily_hard_stop": {
                    "description": "Stop dialing at `daily_stop_time` each day.",
                    "example": true,
                    "type": "boolean"
                },
                "daily_stop_time": {
                    "description": "Hour of day to stop, 0 to 23. Fractions are allowed, so\n`17.5` is 17:30. Required when the hard stop is on.\n",
                    "example": 18,
                    "type": "number"
                },
                "daily_stop_timezone": {
                    "description": "Timezone for the stop time.",
                    "example": "Asia/Kolkata",
                    "type": "string"
                },
                "enable_daily_auto_start": {
                    "description": "Resume dialing at `daily_start_time` each day.",
                    "example": true,
                    "type": "boolean"
                },
                "daily_start_time": {
                    "description": "Hour of day to resume, 0 to 23. Required when auto start\nis on.\n",
                    "example": 9,
                    "type": "number"
                },
                "daily_start_timezone": {
                    "description": "Timezone for the start time.",
                    "example": "Asia/Kolkata",
                    "type": "string"
                },
                "working_days": {
                    "description": "Weekdays the campaign may call on, in the calling window's\ntimezone. On other days it pauses, then resumes by itself on\nthe next working day. Leaving a day out needs both\n`enable_daily_hard_stop` and `enable_daily_auto_start` on.\nHours that run past midnight belong to the day they began.\nOmit to keep the saved days. Turning either switch off\nsets every day again.\n",
                    "example": [
                        "monday",
                        "tuesday",
                        "wednesday",
                        "thursday",
                        "friday",
                        "saturday"
                    ],
                    "items": {
                        "enum": [
                            "monday",
                            "tuesday",
                            "wednesday",
                            "thursday",
                            "friday",
                            "saturday",
                            "sunday"
                        ],
                        "type": "string"
                    },
                    "minItems": 1,
                    "type": "array"
                }
            },
            "required": [
                "bulk_call_id",
                "enable_daily_auto_start",
                "enable_daily_hard_stop"
            ],
            "additionalProperties": true
        },
        "method": "PUT",
        "path": "/calls/bulk_call/{bulk_call_id}/daily-time-control",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Set campaign calling hours",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "setBulkCallNumberActive",
        "description": "Pause or resume a pool number. Stop or resume dialing from one number in the pool.\n\nPause a number that goes bad mid-campaign. Dialing moves to the next number,\nand the paused number keeps its history and counters. You cannot pause the\nlast active number of a running campaign.\n\nSend the state you want, not a toggle, so a retry is harmless.\n\n`assignment_id` is the number's id **within this campaign's pool**, from List rotation pool. It is not the `phone_number_id`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "assignment_id": {
                    "type": "integer",
                    "description": "The `assignment_id` from List rotation pool."
                },
                "is_active": {
                    "description": "`false` pauses the number, `true` resumes it.",
                    "example": false,
                    "type": "boolean"
                }
            },
            "required": [
                "assignment_id",
                "bulk_call_id",
                "is_active"
            ],
            "additionalProperties": true
        },
        "method": "PUT",
        "path": "/calls/bulk_call/{bulk_call_id}/numbers/{assignment_id}",
        "path_params": [
            "bulk_call_id",
            "assignment_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Pause or resume pool number",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "setBulkCallRotation",
        "description": "Change rotation settings. Change how a campaign uses its number pool.\n\nSend only the fields you want to change. At least one field is required.\n\nIt works while the status is `draft`, `scheduled`, `in_progress`, `waiting`,\n`paused`, `auto_paused` or `retry_scheduled`. Any other status is refused\nwith `Cannot edit rotation for status: <status>`. To change which numbers\nare in the pool, use the numbers endpoints.",
        "input_schema": {
            "type": "object",
            "properties": {
                "bulk_call_id": {
                    "type": "integer",
                    "description": "Id of the bulk call campaign."
                },
                "strategy": {
                    "description": "When to move to the next number: every `calls_per_number`\ncalls, on low health score, both, or never.\n",
                    "enum": [
                        "fixed_count",
                        "cpr_threshold",
                        "both",
                        "none"
                    ],
                    "type": "string"
                },
                "calls_per_number": {
                    "description": "Calls before moving on. Used by `fixed_count` and `both`.",
                    "type": "integer"
                },
                "health_threshold": {
                    "description": "Health score below which a number is rotated away from.\nUsed by `cpr_threshold` and `both`.\n",
                    "type": "number"
                },
                "fallback": {
                    "description": "When every number is unhealthy: `pause` the campaign, or\n`continue_best` with the healthiest one.\n",
                    "enum": [
                        "pause",
                        "continue_best"
                    ],
                    "type": "string"
                },
                "call_back_from_different_number": {
                    "description": "When on, a repeat call to the same person goes out from a\ndifferent number than the one that called them last. Needs\ntwo or more numbers in the pool. Must be `true` or `false`.\n",
                    "type": "boolean"
                },
                "skip_known_invalid_numbers": {
                    "description": "When on, a contact is not dialed if the carrier said its\nnumber does not exist, in any campaign of your organization\nin the last 14 days. Must be `true` or `false`.\n",
                    "type": "boolean"
                }
            },
            "required": [
                "bulk_call_id"
            ],
            "additionalProperties": true
        },
        "method": "PUT",
        "path": "/calls/bulk_call/{bulk_call_id}/rotation",
        "path_params": [
            "bulk_call_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Set campaign number rotation",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "setPhoneNumberAutoRenew",
        "description": "Switch auto-renew on a phone number. Turn auto-renew on or off for a number bought from the number shop.\n\nWith auto-renew off, the number is not charged again. It works until the end\nof the period already paid for, then it is released. Turn auto-renew on\nbefore that date and the number renews as normal. Sending the value the\nnumber already has changes nothing and still succeeds.",
        "input_schema": {
            "type": "object",
            "properties": {
                "phone_number": {
                    "description": "The number to switch.",
                    "example": "+15551234567",
                    "type": "string"
                },
                "auto_renew": {
                    "description": "`false` stops renewal, `true` turns it back on. Must be a JSON boolean: a string such as `\"false\"`, a number, or a missing value is refused.",
                    "example": false,
                    "type": "boolean"
                }
            },
            "required": [
                "auto_renew",
                "phone_number"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/phone_number/auto_renew",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Set phone number auto-renew",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "setWhatsappCalling",
        "description": "Turn calling on or off. Turn calling on or off for a Meta Cloud number.\n\nA customer calls this number. It does not place calls. Turning calling on\nneeds every blocking check to pass, or the request answers `409`. Turning it\noff is always allowed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "enabled": {
                    "description": "`true` to turn calling on, `false` to turn it off.",
                    "type": "boolean"
                }
            },
            "required": [
                "enabled",
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "PATCH",
        "path": "/whatsapp/numbers/{number_id}/calling",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Turn WhatsApp calling on or off",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "syncWhatsappTemplates",
        "description": "Sync templates. Pull the number's templates and review statuses from WhatsApp into your\nlist.\n\nRun it after you create or edit a template. It runs at most once a\nminute per number. A second call inside that minute answers `429`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                }
            },
            "required": [
                "number_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/whatsapp/numbers/{number_id}/templates/sync",
        "path_params": [
            "number_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Sync WhatsApp templates",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "testWorkflow",
        "description": "Test a workflow. Run the draft once with `payload` as the trigger data.\n\nEvery node runs for real: WhatsApp messages, SMS, emails and calls go out,\nand CRM records change. Ask the user first, and use their own phone number\nor email in the payload.\n\nIt returns an `execution_id` at once. Poll `getWorkflowExecution` for the\nresult.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                },
                "payload": {
                    "additionalProperties": true,
                    "description": "The trigger data. Nodes read it as `{{ context.<trigger id>.<field> }}`. See `output_example` of the trigger node type for its shape.",
                    "type": "object"
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/test",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Test workflow (runs for real)",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        }
    },
    {
        "name": "updateAgent",
        "description": "Update agent. Update an agent. Send only the fields you want to change.\n\n`post_call_actions` replaces the agent's email, webhook, Omni CRM, Cloud WhatsApp and workflow actions as one set, but only if you send at least one of those types. Google Sheets, Slack, Salesforce, HubSpot and Zoho Bigin actions are replaced only when you send their key. Other actions are kept. If a sent action gives a variable key a new prompt, kept actions with the same key take that prompt too. To change one action alone, use `/agents/{agent_id}/post-call-actions`.\n\n> **Voicemail detection is turned on per account.** If it is off for yours, ask OmniDimension support to turn it on before you configure the `voicemail` object.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "name": {
                    "description": "Name for the agent.",
                    "example": "Customer Support Agent",
                    "type": "string"
                },
                "welcome_message": {
                    "description": "Initial message the agent will say when answering a call.",
                    "example": "Hello! How can I help you today?",
                    "type": "string"
                },
                "is_welcome_message_dynamic": {
                    "description": "When true, the welcome message is treated as a directive the agent uses to generate a tailored greeting for each call, rather than being spoken word for word. When false, the welcome message is spoken exactly as written.",
                    "type": "boolean"
                },
                "is_welcome_message_interruption": {
                    "description": "Allow the caller to interrupt the welcome message. When false, the agent finishes speaking the welcome before listening.",
                    "type": "boolean"
                },
                "is_interruption_allowed": {
                    "description": "Global toggle for whether the caller can interrupt the agent mid-sentence at any point in the call.",
                    "type": "boolean"
                },
                "dynamic_variables": {
                    "additionalProperties": {
                        "type": "string"
                    },
                    "description": "Key/value map used to substitute placeholders in the agent's\nprompt and welcome message at call time. Reference a variable\nin your prompt with `{{variable_name}}`. Useful for\npersonalising the same agent across many calls.\n",
                    "example": {
                        "customer_name": "Jane Doe",
                        "order_id": "ORD-12345"
                    },
                    "type": "object"
                },
                "context_breakdown": {
                    "description": "The agent's prompt sections, each with `title`, `body` and optional `is_enabled`. Sending them replaces the whole list and rebuilds the prompt from the enabled sections in order: each `title` becomes a `# title` heading on its own line, with its `body` below it, the same layout the dashboard uses. A save without `context_breakdown` leaves the prompt unchanged.",
                    "items": {
                        "properties": {
                            "title": {
                                "description": "Title of the breakdown.",
                                "example": "Purpose",
                                "type": "string"
                            },
                            "body": {
                                "description": "Body of the breakdown, the detailed prompt content.",
                                "example": "This agent helps customers with product inquiries and support issues.",
                                "type": "string"
                            },
                            "is_enabled": {
                                "default": true,
                                "description": "Whether this section is included in the prompt.",
                                "type": "boolean"
                            }
                        },
                        "required": [
                            "title",
                            "body"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "call_type": {
                    "description": "`Incoming` for an agent that answers calls, `Outgoing` for one that places them, spelled exactly so. Any other value, `incoming` included, saves as `Outgoing` and the response lists it in `warnings`.",
                    "enum": [
                        "Incoming",
                        "Outgoing"
                    ],
                    "type": "string"
                },
                "timezone": {
                    "description": "IANA timezone for this agent, for example `Asia/Kolkata`. Sets the local date and time the agent works with during calls. If not set, the account timezone is used as fallback. Pass an empty string to clear it.",
                    "example": "America/New_York",
                    "type": "string"
                },
                "transcriber": {
                    "properties": {
                        "provider": {
                            "description": "The speech-to-text provider to use: a `name` from the STT providers list, which returns the ones your organization can use. Leave it out to use your organization's default transcriber.",
                            "example": "deepgram_stream",
                            "type": "string"
                        },
                        "model": {
                            "description": "Transcription model for the selected provider. For\n`deepgram_stream` this is `nova-3` or `nova-2`. Saved only\nfor `deepgram_stream`, `cartesia` and `sarvam`, and only\nwhen `provider` is in the same request.\n",
                            "example": "nova-3",
                            "type": "string"
                        },
                        "language": {
                            "description": "Language code for the transcriber. Format and supported\nvalues depend on the provider (e.g. `en-US` for Deepgram,\n`hi-IN` for Sarvam). `soniox` takes a list of codes, such as\n`[\"en\", \"hi\"]`, and an empty list detects the language. Saved only when `provider` is in the\nsame request and is `deepgram_stream`, `cartesia`, `sarvam`\nor `soniox`.\n",
                            "example": "en-US",
                            "items": {
                                "type": "string"
                            },
                            "type": [
                                "string",
                                "array"
                            ]
                        },
                        "silence_timeout_ms": {
                            "description": "Silence timeout in milliseconds.",
                            "example": 400,
                            "type": "integer"
                        },
                        "should_apply_noise_reduction": {
                            "description": "Reduce background noise on the inbound audio stream before transcription.",
                            "type": "boolean"
                        },
                        "noise_reduction_mode": {
                            "description": "How noise reduction works when it is on. `standard` removes background noise and keeps every voice on the call. `advanced` also removes other voices to focus on one primary speaker, which helps in noisy places but can cut out some words. New agents start on `standard`.",
                            "enum": [
                                "standard",
                                "advanced"
                            ],
                            "example": "advanced",
                            "type": "string"
                        },
                        "interruption_min_words": {
                            "description": "Minimum number of words the caller must say before their speech is treated as an interruption. New agents start at 3.",
                            "example": 3,
                            "minimum": 1,
                            "type": "integer"
                        },
                        "max_call_duration_in_sec": {
                            "description": "Hard upper bound on call length in seconds. The agent will end the call once this is reached.",
                            "example": 600,
                            "minimum": 1,
                            "type": "integer"
                        },
                        "first_ideal_message": {
                            "description": "First nudge spoken when the caller goes silent past the\nidle threshold. Set `is_first_ideal_message_dynamic` to\n`true` to have the LLM regenerate this each time.\n",
                            "type": "string"
                        },
                        "is_first_ideal_message_dynamic": {
                            "description": "When true, `first_ideal_message` is treated as a prompt and the LLM generates a fresh nudge each call.",
                            "type": "boolean"
                        },
                        "second_ideal_message": {
                            "description": "Second nudge spoken if silence continues after the first.",
                            "type": "string"
                        },
                        "is_second_ideal_message_dynamic": {
                            "description": "When true, `second_ideal_message` is treated as a prompt and the LLM generates a fresh nudge each call.",
                            "type": "boolean"
                        },
                        "numerals": {
                            "description": "Convert numbers from words to digits.",
                            "type": "boolean"
                        },
                        "punctuate": {
                            "description": "Add punctuation to the transcript.",
                            "type": "boolean"
                        },
                        "smart_format": {
                            "description": "Apply smart formatting to the transcript.",
                            "type": "boolean"
                        },
                        "diarize": {
                            "description": "Identify different speakers in the transcript.",
                            "type": "boolean"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the speech-to-text transcriber."
                },
                "model": {
                    "properties": {
                        "model": {
                            "description": "The language model to use: a `name` from the LLM providers list, which returns exactly the models your organization can use. Leave it out to use your organization's default model.",
                            "example": "gpt-4.1-mini",
                            "type": "string"
                        },
                        "temperature": {
                            "description": "Controls randomness in the model's output (0.0 to 1.0).",
                            "example": 0.7,
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the language model."
                },
                "voice": {
                    "dependentRequired": {
                        "provider": [
                            "voice_id"
                        ]
                    },
                    "properties": {
                        "provider": {
                            "description": "The voice provider to use: the `service` of a voice from the voices list, which returns only voices your organization can use. Send `voice_id` alongside it. `provider=featured` lists OmniDimension voices. An agent created without `voice` gets the platform default, a Cartesia voice, which every account can use.",
                            "example": "cartesia",
                            "type": "string"
                        },
                        "voice_id": {
                            "description": "The provider's voice identifier, returned in the `name` field of the voices list (not the numeric `id`). Takes effect when `provider` is sent alongside it.",
                            "example": "faf0731e-dfb9-4cfc-8119-259a79b27e12",
                            "type": "string"
                        },
                        "speech_speed": {
                            "default": 1,
                            "description": "Playback speed multiplier for the agent's voice. 1.0 is normal speed.",
                            "maximum": 2,
                            "minimum": 0.5,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for the text-to-speech voice. `provider` and `voice_id` identify the voice together, so send both to change it. `provider` on its own is not accepted, and a `voice_id` on its own leaves the voice as it was. The other fields here apply independently. Leave out `provider` and `voice_id` to use your organization's default voice."
                },
                "web_search": {
                    "properties": {
                        "enabled": {
                            "description": "Enable or disable web search functionality.",
                            "type": "boolean"
                        },
                        "provider": {
                            "description": "The search provider to use.",
                            "enum": [
                                "DuckDuckGo",
                                "openAI"
                            ],
                            "example": "DuckDuckGo",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Configuration for web search capabilities."
                },
                "post_call_actions": {
                    "type": "object",
                    "additionalProperties": true,
                    "description": "Post-call actions: email, webhook, Omni CRM, WhatsApp, workflow, Google Sheets, Slack, Salesforce, HubSpot or Zoho Bigin. On an agent, add them one at a time with addPostCallAction instead. Full shape: https://docs.omnidim.io/docs/per-call-post-call-actions"
                },
                "transfer": {
                    "properties": {
                        "enabled": {
                            "type": "boolean"
                        },
                        "custom_api_enabled": {
                            "description": "Transfer through your Custom API integration.",
                            "type": "boolean"
                        },
                        "transfer_options": {
                            "description": "Where to transfer the call and under what condition. The first matching condition wins. In an agent update, sending this list replaces all saved options. Omit it to keep them unchanged, or send an empty array to clear them.",
                            "items": {
                                "properties": {
                                    "number": {
                                        "description": "Primary phone number to transfer to. Include country code with leading `+`.",
                                        "example": "+15551234567",
                                        "type": "string"
                                    },
                                    "type": {
                                        "default": "static",
                                        "description": "`static` transfers to `number`. `dynamic` lets the agent\npick a number at runtime based on the conversation.\n",
                                        "enum": [
                                            "static",
                                            "dynamic"
                                        ],
                                        "type": "string"
                                    },
                                    "backup_numbers": {
                                        "description": "Backup numbers for when the primary does not answer.\nWhether they are tried depends on the carrier: some\nnumbers bought through OmniDimension in India take one\ntransfer number only, so only `number` is dialed. Check\n`transfer.dialed` on the call log to see what was dialed.\n",
                                        "items": {
                                            "type": "string"
                                        },
                                        "type": "array"
                                    },
                                    "transfer_condition": {
                                        "description": "Natural-language condition that triggers this transfer option.",
                                        "example": "Transfer if the customer asks to speak with a human.",
                                        "type": "string"
                                    },
                                    "transfer_message": {
                                        "description": "Message the agent says to the caller before executing the transfer.",
                                        "example": "Please hold while I connect you to one of our agents.",
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "number",
                                    "transfer_condition",
                                    "transfer_message"
                                ],
                                "type": "object"
                            },
                            "type": "array"
                        }
                    },
                    "type": "object",
                    "description": "Conditional call transfer to a human agent or another number."
                },
                "end_call": {
                    "properties": {
                        "enabled": {
                            "description": "Turn ending the call on or off. Leave it out to keep the current setting. `false` also clears `condition` and `message`.",
                            "type": "boolean"
                        },
                        "condition": {
                            "description": "Natural-language condition that triggers ending the call. Only evaluated when `enabled` is true.",
                            "example": "End the call once the customer's issue is resolved.",
                            "type": "string"
                        },
                        "message": {
                            "description": "What the agent says before hanging up.",
                            "example": "Thank you for contacting us. Have a great day!",
                            "type": "string"
                        },
                        "message_type": {
                            "description": "`static` speaks `message` verbatim. `prompt` treats\n`message_prompt` as an LLM instruction and generates a\nfresh closing line each call (useful for matching the\ncaller's language and tone).\n",
                            "enum": [
                                "static",
                                "prompt"
                            ],
                            "type": "string"
                        },
                        "message_prompt": {
                            "description": "LLM prompt used to generate the closing line when `message_type` is `prompt`.",
                            "example": "End the call politely in the same language the user is speaking.",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Hang up automatically when a condition is met."
                },
                "background_track": {
                    "properties": {
                        "enabled": {
                            "description": "Whether to mix the ambient track under the agent's audio.",
                            "type": "boolean"
                        },
                        "name": {
                            "description": "Ambient track to mix under the agent.",
                            "enum": [
                                "call_center",
                                "filler",
                                "office",
                                "office_1",
                                "restaurant"
                            ],
                            "type": "string"
                        },
                        "volume": {
                            "default": 0.2,
                            "description": "Volume level on a 0–1 scale. Default 0.2.",
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        },
                        "tts_volume_reduction": {
                            "description": "Amount to drop the agent's TTS volume while the ambient track plays, on a 0–1 scale. Helps the voice cut through without raising the overall mix.",
                            "maximum": 1,
                            "minimum": 0,
                            "type": "number"
                        }
                    },
                    "type": "object",
                    "description": "Ambient background noise that plays under the agent's voice."
                },
                "initial_ringing_sound_enabled": {
                    "description": "Plays a ringing tone after the call is picked up, until the agent starts speaking.",
                    "type": "boolean"
                },
                "voicemail": {
                    "properties": {
                        "enabled": {
                            "description": "Detect voicemail and leave your message instead of speaking to a machine.",
                            "type": "boolean"
                        },
                        "message": {
                            "description": "Message to leave when voicemail is detected.",
                            "type": "string"
                        }
                    },
                    "type": "object",
                    "description": "Voicemail / answering-machine handling for outbound calls. Set this with the nested object shown here; the agent object returns these values as the flat fields `voicemail_enabled` and `voicemail_message`. Voicemail detection is turned on per account. If it is off for yours, ask OmniDimension support to turn it on."
                },
                "languages": {
                    "description": "Languages the agent should support. Pass each language as a display-name string exactly as it appears in the dashboard's language picker. Unrecognized names are skipped, and the request is refused when none is recognized. The order is not kept.",
                    "example": [
                        "English (India)",
                        "Hindi"
                    ],
                    "items": {
                        "type": "string"
                    },
                    "type": "array"
                },
                "language_switch_strategy": {
                    "description": "With 2+ languages: `follow_user` (default) follows the caller, `ask_once_allow_request` asks once and switches on request, `ask_once` never switches.",
                    "enum": [
                        "follow_user",
                        "ask_once_allow_request",
                        "ask_once"
                    ],
                    "type": "string"
                },
                "language_tone_selections": {
                    "additionalProperties": {
                        "type": [
                            "integer",
                            "null"
                        ]
                    },
                    "description": "Accent per language, `{\"<language id>\": <tone id or null>}`. Get Agent lists the tones.",
                    "type": "object"
                },
                "screening_detection_enabled": {
                    "description": "Wait out a phone's call screener on outbound calls.",
                    "type": "boolean"
                },
                "memory_pool_id": {
                    "description": "Caller-memory pool id; `null` turns memory off.",
                    "type": [
                        "integer",
                        "null"
                    ]
                },
                "pre_call": {
                    "properties": {
                        "integration_id": {
                            "description": "A Custom API that finds a customer by phone number. Required to turn it on. Runs on every incoming call, so it must only read data.",
                            "type": "integer"
                        },
                        "inputs": {
                            "additionalProperties": {
                                "additionalProperties": true,
                                "type": "object"
                            },
                            "description": "What each API input gets: `{\"from\": \"caller\"}` (their number), `{\"from\": \"called\"}` or `{\"value\": \"text\"}`. Inputs named like a phone number get the caller's number anyway.",
                            "type": "object"
                        },
                        "variables": {
                            "additionalProperties": {
                                "type": "string"
                            },
                            "description": "Variable to reply path: `{\"name\": \"customer.name\"}` fills `{{name}}`. Skip it when the names match.",
                            "type": "object"
                        },
                        "unknown_caller_welcome": {
                            "description": "Said instead of `welcome_message` when one of its variables has no value. Use no variables here.",
                            "type": [
                                "string",
                                "null"
                            ]
                        }
                    },
                    "type": [
                        "object",
                        "null"
                    ],
                    "description": "Looks up an incoming caller in your API before the agent speaks, to fill `{{variables}}` in its welcome and instructions. An update keeps keys you leave out; `null` removes it all. On Jump Starter, Growth and Reseller plans. See [Set up with code](/docs/agent/call-behavior/pre-call-api/set-up-with-code)."
                }
            },
            "required": [
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "PUT",
        "path": "/agents/{agent_id}",
        "path_params": [
            "agent_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Update agent",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "updateCalendlyIntegration",
        "description": "Update Calendly integration. Choose which Calendly event type the agent books, by its `uri` from List\nCalendly event types. Only the person who connected the integration can\nchange it.",
        "input_schema": {
            "type": "object",
            "properties": {
                "integration_id": {
                    "type": "integer",
                    "description": "The Calendly integration's id, from List integrations."
                },
                "event_type_uri": {
                    "description": "One of the account's active event types, from List Calendly event types.",
                    "type": "string"
                }
            },
            "required": [
                "event_type_uri",
                "integration_id"
            ],
            "additionalProperties": true
        },
        "method": "PATCH",
        "path": "/integrations/calendly/{integration_id}",
        "path_params": [
            "integration_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Update Calendly integration",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "updateClonedVoice",
        "description": "Update a cloned voice. Change the name, description or gender of a cloned voice.",
        "input_schema": {
            "type": "object",
            "properties": {
                "voice_id": {
                    "type": "integer",
                    "description": "Id of the cloned voice."
                },
                "name": {
                    "description": "1 to 100 characters.",
                    "type": "string"
                },
                "description": {
                    "type": "string"
                },
                "gender": {
                    "enum": [
                        "male",
                        "female"
                    ],
                    "type": "string"
                }
            },
            "required": [
                "voice_id"
            ],
            "additionalProperties": true
        },
        "method": "PATCH",
        "path": "/voices/{voice_id}",
        "path_params": [
            "voice_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Update cloned voice",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "updatePostCallAction",
        "description": "Update a post-call action. Change fields of one post-call action. Fields you don't send keep their value. The `type` cannot change.",
        "input_schema": {
            "type": "object",
            "properties": {
                "agent_id": {
                    "type": "integer",
                    "description": "The ID of the agent."
                },
                "action_id": {
                    "type": "integer",
                    "description": "The ID of the post-call action."
                },
                "type": {
                    "description": "The channel. It cannot change after the action is created:\ndelete it and add a new one. `google_sheets`, `slack`,\n`salesforce`, `hubspot` and `zoho_bigin` deliver through an\naccount connected in the dashboard: pass its id as\n`integration_id` (see List integrations).\n",
                    "enum": [
                        "email",
                        "webhook",
                        "omni_crm",
                        "cloud_whatsapp",
                        "workflow",
                        "google_sheets",
                        "slack",
                        "salesforce",
                        "hubspot",
                        "zoho_bigin"
                    ],
                    "type": "string"
                },
                "integration_id": {
                    "description": "`google_sheets`, `slack`, `salesforce`, `hubspot`, `zoho_bigin`\nonly, required: the id of your integration of that type.\n",
                    "type": "integer"
                },
                "spreadsheet_id": {
                    "description": "`google_sheets` only, required: the id in the sheet's URL, the\npart after `/d/`.\n",
                    "example": "1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms",
                    "type": "string"
                },
                "spreadsheet_name": {
                    "description": "`google_sheets` only: the sheet's name, for display.",
                    "type": "string"
                },
                "worksheet_name": {
                    "description": "`google_sheets` only: the tab to append to. Defaults to `Sheet1`.",
                    "example": "Calls",
                    "type": "string"
                },
                "channel_id": {
                    "description": "`slack` only: the channel id. Send this or `channel_name`.",
                    "example": "C08RTQ1NY81",
                    "type": "string"
                },
                "channel_name": {
                    "description": "`slack` only: the channel name. Send this or `channel_id`.",
                    "example": "sales",
                    "type": "string"
                },
                "object_name": {
                    "description": "`salesforce`: `Lead` (default), `Contact`, `Account`,\n`Opportunity`, `Case`, `Task` or `Product`. `hubspot`, required:\n`contact`, `company`, `deal` or `ticket`. Both send a fixed set of\nfields for the chosen object, so they take no `extracted_variables`.\n",
                    "type": "string"
                },
                "create_call_log": {
                    "description": "`zoho_bigin` only: log the call in Zoho Bigin. Defaults to true.",
                    "type": "boolean"
                },
                "update_contact": {
                    "description": "`zoho_bigin` only: update a matching contact with what the call captured. Defaults to true.",
                    "type": "boolean"
                },
                "create_contact": {
                    "description": "`zoho_bigin` only: create a contact when no contact matches. Defaults to true.",
                    "type": "boolean"
                },
                "action": {
                    "description": "`salesforce` only: `upsert` finds the record by the caller's number\nand updates it or creates it. `create` creates a new record every\ncall. Defaults to `create`.\n",
                    "enum": [
                        "create",
                        "upsert"
                    ],
                    "type": "string"
                },
                "match_field": {
                    "description": "`salesforce` only, with `upsert`: the phone field the caller's number is looked up in. Defaults to `Phone`.",
                    "example": "Phone",
                    "type": "string"
                },
                "log_call": {
                    "description": "`salesforce` only: log the call on the record, with the summary and recording link. Defaults to false.",
                    "type": "boolean"
                },
                "add_note": {
                    "description": "`salesforce` only: add the call summary as a note on the record. Defaults to false.",
                    "type": "boolean"
                },
                "recipients": {
                    "description": "`email` only, required: the addresses to notify.",
                    "example": [
                        "support@acme-corp.io"
                    ],
                    "items": {
                        "format": "email",
                        "type": "string"
                    },
                    "type": "array"
                },
                "url": {
                    "description": "`webhook` only, required: the endpoint that receives a POST with the call payload.",
                    "example": "https://crm.acme-corp.io/omnidim-callback",
                    "format": "uri",
                    "type": "string"
                },
                "phone_number_id": {
                    "description": "`cloud_whatsapp` only, required: your Cloud WhatsApp number the message is sent from. Also send `template_id` or `templates`, or nothing is sent.",
                    "type": "integer"
                },
                "template_id": {
                    "description": "`cloud_whatsapp` only: an approved template on that number.",
                    "type": "integer"
                },
                "template_variables": {
                    "description": "`cloud_whatsapp` only: which extracted variable fills each template placeholder.",
                    "items": {
                        "properties": {
                            "index": {
                                "description": "The placeholder number, as a string.",
                                "example": "1",
                                "type": "string"
                            },
                            "extracted_var": {
                                "description": "The key of the extracted variable whose value fills this placeholder.",
                                "example": "customer_name",
                                "type": "string"
                            }
                        },
                        "type": "object"
                    },
                    "type": "array"
                },
                "templates": {
                    "description": "`cloud_whatsapp` only: one or more templates to send.",
                    "items": {
                        "description": "One Cloud WhatsApp template to send after the call.",
                        "properties": {
                            "template_id": {
                                "description": "An approved template on the chosen number.",
                                "type": "integer"
                            },
                            "usage_description": {
                                "description": "When this template should be sent. After the call, the model reads\nthese descriptions to choose which templates fit the conversation.\n",
                                "example": "Send when the caller books an appointment.",
                                "type": "string"
                            },
                            "always_send": {
                                "description": "Send this template after every call, whichever templates the model chooses.",
                                "type": "boolean"
                            },
                            "variable_mappings": {
                                "description": "How to fill each template placeholder.",
                                "items": {
                                    "properties": {
                                        "index": {
                                            "description": "The placeholder number, as a string.",
                                            "example": "1",
                                            "type": "string"
                                        },
                                        "extracted_var": {
                                            "description": "The extracted variable whose value fills this placeholder.",
                                            "type": "string"
                                        },
                                        "static_value": {
                                            "description": "A fixed value for this placeholder. When set, it is used\ninstead of the extracted variable.\n",
                                            "type": "string"
                                        },
                                        "mode": {
                                            "description": "Which input the dashboard shows for this placeholder. It\ndoes not change the value sent: a `static_value` is used\nfirst, then the extracted variable, then `fallback_value`.\n",
                                            "enum": [
                                                "variable",
                                                "static"
                                            ],
                                            "type": "string"
                                        },
                                        "fallback_value": {
                                            "description": "The value to use when the variable is not extracted.",
                                            "type": "string"
                                        }
                                    },
                                    "type": "object"
                                },
                                "type": "array"
                            }
                        },
                        "type": "object"
                    },
                    "type": "array"
                },
                "workflow_id": {
                    "description": "`workflow` only, required: the workflow to run. It must have a published version, or the action is skipped.",
                    "type": "integer"
                },
                "include": {
                    "description": "Which sections to include.",
                    "items": {
                        "enum": [
                            "summary",
                            "extracted_variables",
                            "fullConversation",
                            "sentiment"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                },
                "extracted_variables": {
                    "description": "Variables the model should pull out of the conversation. A key\nalready used by another action on this agent must have the same\nprompt, or the request is refused with `400`. Other actions are\nnever changed to match.\n",
                    "items": {
                        "properties": {
                            "key": {
                                "description": "Unique identifier for the variable in the post-call payload.",
                                "example": "customer_issue",
                                "type": "string"
                            },
                            "prompt": {
                                "description": "Instruction for the model on what to pull out of the conversation.",
                                "example": "Identify the main issue the customer is experiencing.",
                                "type": "string"
                            }
                        },
                        "required": [
                            "key",
                            "prompt"
                        ],
                        "type": "object"
                    },
                    "type": "array"
                },
                "trigger_call_statuses": {
                    "description": "Call outcomes that fire this action. Omit to use the default\n(`completed`, `voicemail_detected`).\n",
                    "items": {
                        "enum": [
                            "completed",
                            "voicemail_detected",
                            "failed",
                            "no-answer",
                            "busy",
                            "canceled"
                        ],
                        "type": "string"
                    },
                    "type": "array"
                }
            },
            "required": [
                "action_id",
                "agent_id"
            ],
            "additionalProperties": true
        },
        "method": "PATCH",
        "path": "/agents/{agent_id}/post-call-actions/{action_id}",
        "path_params": [
            "agent_id",
            "action_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Update a post-call action",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "uploadKnowledgeBaseFile",
        "description": "Upload file to knowledge base. Upload a PDF file. The file content must be Base64 encoded.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file": {
                    "description": "Base64-encoded file content.",
                    "type": "string"
                },
                "filename": {
                    "description": "Filename including the `.pdf` extension.",
                    "example": "sample.pdf",
                    "type": "string"
                }
            },
            "required": [
                "file",
                "filename"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/knowledge_base/create",
        "path_params": [],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Upload knowledge base file",
            "readOnlyHint": false,
            "destructiveHint": false,
            "idempotentHint": false,
            "openWorldHint": false
        }
    },
    {
        "name": "validateWorkflow",
        "description": "Validate a workflow draft. Check the draft and list what blocks publish.\n\nIt changes nothing. Call it after your edits and fix every error before\n`publishWorkflow`.",
        "input_schema": {
            "type": "object",
            "properties": {
                "workflow_id": {
                    "type": "integer",
                    "description": "Id of the workflow."
                }
            },
            "required": [
                "workflow_id"
            ],
            "additionalProperties": true
        },
        "method": "POST",
        "path": "/workflows/{workflow_id}/validate",
        "path_params": [
            "workflow_id"
        ],
        "query_params": [],
        "header_params": [],
        "annotations": {
            "title": "Validate workflow",
            "readOnlyHint": true,
            "destructiveHint": false,
            "idempotentHint": true,
            "openWorldHint": false
        }
    },
    {
        "name": "whatsappCampaignActions",
        "description": "Launch, pause, resume or cancel a WhatsApp campaign.\n\nSet `action` to pick what to do.\n\n`launch`: Launch a campaign. Start a draft campaign and queue every pending contact once.\n\nIt needs at least one contact, unless `data_source` is `webhook`. Launch\nchecks the plan's monthly broadcast allowance and the wallet balance.\n`Idempotency-Key` is required, so a retry does not start it twice.\n\n`pause`: Pause a campaign. Stop sending until you resume.\n\nOnly a running campaign can be paused. A pause you make by hand is never\nresumed automatically.\n\n`resume`: Resume a campaign. Resume a paused campaign.\n\nPending contacts are sent. A contact already sent is never sent again.\nResume checks the wallet and allowance again, so it can answer `402`.\n\n`cancel`: Cancel a campaign. Stop a campaign for good. Contacts not yet sent are not sent. A completed\nor already-canceled campaign cannot be canceled.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "launch",
                        "pause",
                        "resume",
                        "cancel"
                    ],
                    "description": "What to do: launch, pause, resume, cancel."
                },
                "campaign_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp campaign, from `listWhatsappCampaigns`."
                },
                "Idempotency-Key": {
                    "type": "string",
                    "maxLength": 255,
                    "description": "Only for `launch`. A unique string you choose, up to 255 characters. Required on this\nroute. The same key with the same body replays the first answer for\n24 hours instead of acting twice. A different body with the same key\nanswers `409`."
                }
            },
            "required": [
                "action",
                "campaign_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Control WhatsApp campaign",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        },
        "field": "action",
        "actions": {
            "launch": {
                "operation": "launchWhatsappCampaign",
                "method": "POST",
                "path": "/whatsapp/campaigns/{campaign_id}/launch",
                "path_params": [
                    "campaign_id"
                ],
                "query_params": [],
                "header_params": [
                    "Idempotency-Key"
                ],
                "inputs": [
                    "campaign_id",
                    "Idempotency-Key"
                ],
                "required": [
                    "Idempotency-Key",
                    "campaign_id"
                ],
                "sends_field": false
            },
            "pause": {
                "operation": "pauseWhatsappCampaign",
                "method": "POST",
                "path": "/whatsapp/campaigns/{campaign_id}/pause",
                "path_params": [
                    "campaign_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "campaign_id"
                ],
                "required": [
                    "campaign_id"
                ],
                "sends_field": false
            },
            "resume": {
                "operation": "resumeWhatsappCampaign",
                "method": "POST",
                "path": "/whatsapp/campaigns/{campaign_id}/resume",
                "path_params": [
                    "campaign_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "campaign_id"
                ],
                "required": [
                    "campaign_id"
                ],
                "sends_field": false
            },
            "cancel": {
                "operation": "cancelWhatsappCampaign",
                "method": "POST",
                "path": "/whatsapp/campaigns/{campaign_id}/cancel",
                "path_params": [
                    "campaign_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "campaign_id"
                ],
                "required": [
                    "campaign_id"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "whatsappConversationActions",
        "description": "Take a conversation from the agent so your team answers, or hand it back to the agent.\n\nSet `action` to pick what to do.\n\n`take_over`: Take over a conversation. Take the conversation from the agent, so it stops replying and your team\nanswers.\n\nRepeating it changes nothing. Hand it back with\n`whatsappConversationActions` with `action` `hand_back` when the person is done.\n\n`hand_back`: Hand a conversation back. Give the conversation back to the agent and clear any pause.\n\nThe agent answers the customer's next message. Repeating it changes nothing.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "take_over",
                        "hand_back"
                    ],
                    "description": "What to do: take_over, hand_back."
                },
                "conversation_id": {
                    "type": "string",
                    "description": "A conversation id: the number id, a dash, then the customer's phone\ndigits, such as `412-919876543210`. From\n[listWhatsappConversations](/docs/api-reference/whatsapp/listWhatsappConversations).\n"
                }
            },
            "required": [
                "action",
                "conversation_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Take over or hand back WhatsApp conversation",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": false
        },
        "field": "action",
        "actions": {
            "take_over": {
                "operation": "takeOverWhatsappConversation",
                "method": "POST",
                "path": "/whatsapp/conversations/{conversation_id}/take_over",
                "path_params": [
                    "conversation_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "conversation_id"
                ],
                "required": [
                    "conversation_id"
                ],
                "sends_field": false
            },
            "hand_back": {
                "operation": "handBackWhatsappConversation",
                "method": "POST",
                "path": "/whatsapp/conversations/{conversation_id}/hand_back",
                "path_params": [
                    "conversation_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "conversation_id"
                ],
                "required": [
                    "conversation_id"
                ],
                "sends_field": false
            }
        }
    },
    {
        "name": "whatsappNumberActions",
        "description": "Change a WhatsApp number's settings, or block and unblock contacts on WhatsApp.\n\nSet `action` to pick what to do.\n\n`update_settings`: Update number settings. Change any of a number's name, agent replies, reply touches, and welcome\nprompts and commands. Only the fields you send change.\n\n`automation` replaces both lists at Meta: send the full lists you want,\nand empty lists to clear them. Meta Cloud numbers only. When Meta refuses\nit, nothing else changes either.\n\nTurning `voice` on is billed per second of audio: the first try returns\n`400 voice_charges_not_acknowledged` with the rate in `voice_billing`.\nShow the rate, then send again with `acknowledge_voice_charges: true`.\n\n`block`: Block contacts. Block up to 100 contacts on WhatsApp for this number, so they cannot\nmessage it and it cannot message them. Meta Cloud numbers only.\n`failed` lists the ones WhatsApp did not block.\n\n`unblock`: Unblock contacts. Unblock up to 100 contacts on WhatsApp for this number. Meta Cloud numbers only.",
        "input_schema": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": [
                        "update_settings",
                        "block",
                        "unblock"
                    ],
                    "description": "What to do: update_settings, block, unblock."
                },
                "number_id": {
                    "type": "integer",
                    "description": "Id of a WhatsApp number in your workspace, from\n[listWhatsappNumbers](/docs/api-reference/whatsapp/listWhatsappNumbers).\nA number in another workspace answers `404`.\n"
                },
                "name": {
                    "description": "Only for `update_settings`. The number's name in your workspace. WhatsApp's display name does not change.",
                    "maxLength": 64,
                    "minLength": 1,
                    "type": "string"
                },
                "agent_replies": {
                    "description": "Only for `update_settings`. Whether the agent answers customers' messages on this number.",
                    "type": "boolean"
                },
                "touches": {
                    "description": "Only for `update_settings`. Reply touches to turn on or off; send only the ones to change. Meta\nCloud numbers only.",
                    "minProperties": 1,
                    "properties": {
                        "typing": {
                            "description": "Mark the customer's message read and show typing while the agent writes.",
                            "type": "boolean"
                        },
                        "quote": {
                            "description": "Send each reply as a reply to the message it answers.",
                            "type": "boolean"
                        },
                        "react": {
                            "description": "Let the agent react to a message with an emoji.",
                            "type": "boolean"
                        },
                        "buttons": {
                            "description": "Let the agent send a tap-to-call button, or ask for a location or a phone number.",
                            "type": "boolean"
                        },
                        "voice": {
                            "description": "Let the agent reply with voice notes. Billed per second of audio; needs `acknowledge_voice_charges`.",
                            "type": "boolean"
                        }
                    },
                    "type": "object"
                },
                "acknowledge_voice_charges": {
                    "description": "Only for `update_settings`. `true` to accept the voice note rate when turning `voice` on.",
                    "type": "boolean"
                },
                "automation": {
                    "description": "Only for `update_settings`. Welcome prompts and commands customers see when they open a chat (Meta Cloud numbers only).",
                    "properties": {
                        "prompts": {
                            "description": "Up to 4 welcome prompts a customer can tap to start.",
                            "items": {
                                "maxLength": 80,
                                "type": "string"
                            },
                            "maxItems": 4,
                            "type": "array"
                        },
                        "commands": {
                            "description": "Up to 30 commands a customer can type after `/`.",
                            "items": {
                                "properties": {
                                    "name": {
                                        "description": "The command without `/`, no spaces.",
                                        "maxLength": 32,
                                        "type": "string"
                                    },
                                    "description": {
                                        "maxLength": 256,
                                        "type": "string"
                                    }
                                },
                                "required": [
                                    "name",
                                    "description"
                                ],
                                "type": "object"
                            },
                            "maxItems": 30,
                            "type": "array"
                        }
                    },
                    "type": "object"
                },
                "customers": {
                    "description": "Only for `block`, `unblock`. Customers' numbers in international format, such as `+15551234567`.",
                    "items": {
                        "type": "string"
                    },
                    "maxItems": 100,
                    "minItems": 1,
                    "type": "array"
                }
            },
            "required": [
                "action",
                "number_id"
            ],
            "additionalProperties": true
        },
        "annotations": {
            "title": "Change WhatsApp number settings",
            "readOnlyHint": false,
            "destructiveHint": true,
            "idempotentHint": false,
            "openWorldHint": true
        },
        "field": "action",
        "actions": {
            "update_settings": {
                "operation": "updateWhatsappNumberSettings",
                "method": "PATCH",
                "path": "/whatsapp/numbers/{number_id}/settings",
                "path_params": [
                    "number_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "number_id",
                    "name",
                    "agent_replies",
                    "touches",
                    "acknowledge_voice_charges",
                    "automation"
                ],
                "required": [
                    "number_id"
                ],
                "sends_field": false
            },
            "block": {
                "operation": "blockWhatsappContacts",
                "method": "POST",
                "path": "/whatsapp/numbers/{number_id}/blocked",
                "path_params": [
                    "number_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "number_id",
                    "customers"
                ],
                "required": [
                    "customers",
                    "number_id"
                ],
                "sends_field": false
            },
            "unblock": {
                "operation": "unblockWhatsappContacts",
                "method": "POST",
                "path": "/whatsapp/numbers/{number_id}/blocked/remove",
                "path_params": [
                    "number_id"
                ],
                "query_params": [],
                "header_params": [],
                "inputs": [
                    "number_id",
                    "customers"
                ],
                "required": [
                    "customers",
                    "number_id"
                ],
                "sends_field": false
            }
        }
    }
]"""

TOOLS: Final[list[Tool]] = json.loads(_TOOLS_JSON)
