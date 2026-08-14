# Cấu trúc dữ liệu (Data Structure) gợi ý cho Module Pipe Sizing

Dưới đây là cấu trúc JSON được thiết kế để tối ưu hóa việc tra cứu và tính toán bằng Python (map với Pydantic/Dataclasses).

## 1. Danh mục ống (Pipe Catalog)
```json
{
  "pipe_catalog": {
    "steel_sch40": {
      "material_name": "Carbon Steel Schedule 40",
      "roughness_mm": 0.045,
      "hazen_williams_c": 140,
      "sizes": {
        "15": { "nps": "1/2\"", "od_mm": 21.3, "id_mm": 15.8, "wall_thk_mm": 2.77 },
        "20": { "nps": "3/4\"", "od_mm": 26.7, "id_mm": 20.9, "wall_thk_mm": 2.87 },
        "25": { "nps": "1\"", "od_mm": 33.4, "id_mm": 26.6, "wall_thk_mm": 3.38 },
        "100": { "nps": "4\"", "od_mm": 114.3, "id_mm": 102.3, "wall_thk_mm": 6.02 }
      }
    }
  }
}
```

## 2. Danh mục phụ kiện (Fitting Catalog)
```json
{
  "fitting_catalog": {
    "elbow_90_std": {
      "name": "Co 90 độ",
      "type": "elbow",
      "loss_method": "both",
      "k_factor": 0.35, 
      "equivalent_lengths_m": {
        "50": 1.5,
        "100": 3.2
      }
    },
    "gate_valve": {
      "name": "Van cổng",
      "type": "valve",
      "k_factor": 0.17
    }
  }
}
```

## 3. Cấu trúc Dự án (Project Session)
```json
{
  "project_id": "PRJ-001",
  "project_name": "Chiller System Design",
  "calculation_settings": {
    "safety_factor": 1.1,
    "friction_formula": "darcy_weisbach",
    "max_velocity_m_s": 2.5
  },
  "segments": [
    {
      "segment_id": "1-2",
      "is_critical_path": true,
      "flow_rate_lps": 109.95,
      "length_m": 25.8,
      "selected_dn": 300,
      "fittings": [
        { "fitting_id": "elbow_90_std", "quantity": 2 }
      ],
      "results": {
        "velocity_m_s": 1.41,
        "total_segment_loss_pa": 32246.2
      }
    }
  ],
  "pump_head_summary": {
    "total_head_pa": 158996.4,
    "safety_adjusted_head_mH2O": 17.8
  }
}
```
