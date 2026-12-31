frappe.ui.form.on("Supplier", {
	async country(frm) {
		const country = frm.doc.country;
		if (!country) return;

		const { message } = await frappe.db.get_value("Country", country, "code");
		if (frm.doc.country === country) {
			frm.set_value("country_code", (message?.code || "").toUpperCase());
		}
	},
});
