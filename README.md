# nz-rental-mcp

An [MCP](https://modelcontextprotocol.io) server that helps people moving to the Wellington region compare areas before they rent. Connect it to an AI assistant and ask questions in plain English. The answers come from official New Zealand government data.

## What you can ask

| Question | Tool |
|---|---|
| How much is a 2-bedroom apartment in Thorndon? | `get_rent` |
| Has rent in Porirua gone up or down? | `get_rent_trend` |
| Which primary schools are in Karori? | `find_schools` |
| Is renting in Lower Hutt getting more or less affordable? | `get_rent_affordability_change` |

### How places are matched

- **Council areas** (Wellington City, Porirua City, Lower Hutt City, Upper Hutt City, Kapiti Coast, Masterton, Carterton, South Wairarapa) use monthly data.
- **Suburbs** use quarterly data, which can be broken down by dwelling type and number of bedrooms. A name can match several statistical areas: "Karori" returns Karori East, North, Park and South.
- If a suburb has no data of its own (for example Te Aro), the answer uses its council area and says so.
- Places outside the Wellington region are not covered.

## Demo

These are answers from Claude, using the hosted server.

How rent has changed in a council area:

![Asking how rents have changed in Porirua](docs/images/porirua-rent-trend.png)

When there are too few leases to report a figure, the answer says so and gives the nearest one it has:

![Asking about the rent for a 2-bedroom flat in Karori](docs/images/karori-flat-rent.png)

Schools, with enrolment zones and ERO review links:

![Asking which schools are in Thorndon](docs/images/thorndon-schools.png)

## Try it in Claude

There is nothing to install. You need a Claude account; the free plan allows one custom connector.

1. Open [Connectors](https://claude.ai/customize/connectors) and choose **+ Add**, then **Add custom connector**.
2. Paste this URL and continue:

   ```
   https://nz-rental-uat.calmdune-8d84348a.australiaeast.azurecontainerapps.io/mcp
   ```

3. Choose **No sign-in**, then **Add**.
4. In a new chat, select **+**, then **Connectors**, and turn it on. Ask one of the questions above.

The URL is for AI apps, so it shows an error in a web browser. The server stops when nobody is using it, so the first answer can take longer.

It runs as a container on Azure Container Apps. The scripts that set it up and deploy it are in [infra/azure](infra/azure).

## Run it on your computer

You need [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/sherryliutw/nz-rental-mcp.git
cd nz-rental-mcp
uv sync
```

### Download the rent data

The Tenancy Services website does not allow automated downloads, so the two rent files are downloaded by hand. Go to the [rental bond data page](https://www.tenancy.govt.nz/about-tenancy-services/data-and-statistics/rental-bond-data/) and download:

1. **By territorial authority** (monthly, council areas)
2. **Detailed quarterly report** (quarterly, suburbs)

Save both files in the `data/` folder without renaming them. When newer files come out, add them to the same folder: the server always uses the newest one.

To keep the files somewhere else, set `NZ_RENTAL_DATA_DIR` to that folder.

School and affordability data are downloaded automatically.

### Connect it to an MCP client

For Claude Code:

```bash
claude mcp add nz-rental -- uv --directory /path/to/nz-rental-mcp run nz-rental-mcp
```

For Claude Desktop, add this to `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "nz-rental": {
      "command": "uv",
      "args": ["--directory", "/path/to/nz-rental-mcp", "run", "nz-rental-mcp"]
    }
  }
}
```

### Run the tests

```bash
uv run pytest
```

## Data sources

| Data | Source |
|---|---|
| Rent (council areas and suburbs) | [MBIE rental bond data](https://www.tenancy.govt.nz/about-tenancy-services/data-and-statistics/rental-bond-data/) |
| Schools | [Ministry of Education directory of educational institutions](https://catalogue.data.govt.nz/dataset/directory-of-educational-institutions) |
| Rent affordability | [HUD Local Housing Statistics](https://catalogue.data.govt.nz/dataset/local-housing-statistics-dashboard) |
| Suburb (SA2) names | [Stats NZ Statistical Area 2 2018](https://datafinder.stats.govt.nz/) |

Rent figures are the median rent agreed on new tenancies, not landlords' asking prices.

## Licence

MIT. See [LICENSE](LICENSE).
