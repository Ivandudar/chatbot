get_drugs_for_client = """

WITH target_pharmacy AS (
    SELECT id, name, phone
    FROM pharmacies
    WHERE phone = '{phone_number}'
    LIMIT 1
)
SELECT 
    tp.id AS pharmacy_id,
    tp.name AS pharmacy_name,
    tp.phone AS pharmacy_phone,
    COALESCE(
        JSON_AGG(
            JSON_BUILD_OBJECT(
                'prescription_id', pr.id,
                'drug', pr.drug,
                'count', pr.count
            )
        ), '[]'
    ) AS prescriptions
FROM target_pharmacy tp
LEFT JOIN LATERAL (
    SELECT *
    FROM prescriptions pr
    WHERE pr.pharmacy_id = tp.id
    ORDER BY pr.id
    LIMIT {limit}
) pr ON true
GROUP BY tp.id, tp.name, tp.phone;


"""