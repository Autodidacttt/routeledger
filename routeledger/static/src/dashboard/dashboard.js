import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { formatCurrency } from "@web/core/currency";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { formatFloat } from "@web/core/utils/numbers";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

export class RouteLedgerDashboard extends Component {
    static template = "routeledger.Dashboard";
    static components = { Layout };
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.display = { controlPanel: {} };
        this.state = proxy({ data: { sections: [] } });
        // The server decides which numbers this user may see.
        onWillStart(async () => {
            this.state.data = await this.orm.call("routeledger.dashboard", "get_data", []);
        });
    }

    money(amount) {
        return formatCurrency(amount, this.state.data.costs.currency_id);
    }

    decimal(value) {
        return formatFloat(value, { digits: [16, 2] });
    }

    // Open the records behind a number, using the same filter that counted them.
    openRecords(action) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: action.name,
            res_model: action.res_model,
            domain: action.domain,
            views: [
                [false, "list"],
                [false, "kanban"],
                [false, "form"],
            ],
        });
    }

    openVehicle(id) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "routeledger.vehicle",
            res_id: id,
            views: [[false, "form"]],
        });
    }

    openReport() {
        this.action.doAction("routeledger.cost_report_action");
    }
}

registry.category("actions").add("routeledger.Dashboard", RouteLedgerDashboard);
