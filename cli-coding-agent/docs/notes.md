# AI Agents

## References
* [Open AI - A Practical Guide to Build AI Agents](https://openai.com/business/guides-and-resources/a-practical-guide-to-building-ai-agents)

## What are AI Agents ?
Agents are AI systems that independently accomplish tasks on your behalf.


## JSON Schema

A JSON schema describes what fields are expected, and how the values are represented in a JSON document or object. The JSON schema is itself written in JSON:

```json
{
  "type": "object",
  "properties": {
    "first_name": { "type": "string" },
    "last_name": { "type": "string" },
    "birthday": { "type": "string", "format": "date" },
    "address": {
       "type": "object",
       "properties": {
         "street_address": { "type": "string" },
         "city": { "type": "string" },
         "state": { "type": "string" },
         "country": { "type" : "string" }
       }
    }
  }
}
```

A JSON object adhering to the above shema:

```json
{
  "first_name": "George",
  "last_name": "Washington",
  "birthday": "1732-02-22",
  "address": {
    "street_address": "3200 Mount Vernon Memorial Highway",
    "city": "Mount Vernon",
    "state": "Virginia",
    "country": "United States"
  }
}
```