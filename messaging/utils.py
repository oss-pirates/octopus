def format_sms_costs(costs):
    costs = costs / 100
    return f"{costs:.2f}".replace(".", ",")
