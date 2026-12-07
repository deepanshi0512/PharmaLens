import httpx
API_URL="https://dailymed.nlm.nih.gov/dailymed/services/v2/spls.json"
def check_api():
    print("Fetching the first 5 DailyMed labels...")
    response=httpx.get(
        API_URL,
        params={
            "pagesize":5,
            "page":1
        },
        timeout=30
    )
    response.raise_for_status()
    result=response.json()
    metadata=result.get("metadata",{})
    print("\nPagination informtaion:")
    print("Total records:",metadata.get("total_elements"))
    print("Total pages:",metadata.get("total_pages"))
    print("Current page:",metadata.get("current_page"))
    print("\nFirst 5 labels:")
    for item in result.get("data",[]):
        print(
            f"Title: {item.get('title')}\n"
            f"SET ID: {item.get('setid')}\n"
            f"Version: {item.get('spl_version')}\n"
        )

if __name__=="__main__":
    check_api()
    