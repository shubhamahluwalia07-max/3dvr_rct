from flask import request, jsonify, render_template, redirect, url_for, flash, current_app, send_from_directory
from . import periarticular_rct_bp
from .models import (
    db, PatientCRF, DashScore, LefsScore, JoelMattaScore, PicadoLopezBloodLoss,
    Gender, FractureRegion, AssessmentInterval, ArticularStepOff, ArticularGap,
    AcetabularRoofAngle, JointCongruency, OsteoarthritisProgression
)

@periarticular_rct_bp.route('/patients', methods=['POST'])
@periarticular_rct_bp.route('/add_patient', methods=['POST'])
def create_patient():
    """
    Creates a new Patient Case Record Form (CRF) record.
    Supports both JSON payload (for API testing) and Form submission (from UI).
    """
    if request.is_json:
        data = request.get_json() or {}
    else:
        data = request.form or {}

    try:
        # Validate and convert raw strings to Python Enums
        try:
            gender = Gender(data.get('gender'))
        except ValueError:
            message = f"Invalid gender. Must be one of: {[e.value for e in Gender]}"
            if request.is_json:
                return jsonify({"status": "error", "message": message}), 400
            flash(message, "danger")
            return render_template('add_patient.html', error=message)

        try:
            fracture_region = FractureRegion(data.get('fracture_region'))
        except ValueError:
            message = f"Invalid fracture region. Must be one of: {[e.value for e in FractureRegion]}"
            if request.is_json:
                return jsonify({"status": "error", "message": message}), 400
            flash(message, "danger")
            return render_template('add_patient.html', error=message)

        # Handle 3D fabrication file upload if form POST
        model_path = None
        if not request.is_json and 'custom_fabricated_model' in request.files:
            custom_model = request.files['custom_fabricated_model']
            if custom_model and custom_model.filename:
                import os
                from werkzeug.utils import secure_filename
                
                # Check / initialize config variable for path
                upload_dir = current_app.config.get('CUSTOM_MODELS_UPLOAD_FOLDER')
                if not upload_dir:
                    upload_dir = os.path.join(current_app.root_path, 'uploads', 'models')
                    current_app.config['CUSTOM_MODELS_UPLOAD_FOLDER'] = upload_dir
                
                os.makedirs(upload_dir, exist_ok=True)
                
                filename = secure_filename(f"{data.get('cr_no')}_{custom_model.filename}")
                filepath = os.path.join(upload_dir, filename)
                custom_model.save(filepath)
                # Store the relative file path to the custom_fabricated_model_path column
                model_path = f"uploads/models/{filename}"

        patient = PatientCRF(
            name=data.get('name'),
            cr_no=data.get('cr_no'),
            randomisation_no=data.get('randomisation_no'),
            age=int(data.get('age', 0)) if data.get('age') else 0,
            gender=gender,
            diagnosis=data.get('diagnosis'),
            fracture_region=fracture_region,
            mechanism_of_injury=data.get('mechanism_of_injury'),
            treatment=data.get('treatment'),
            custom_fabricated_model_path=model_path
        )
        db.session.add(patient)
        
        # Flush patient to get ID before adding scores
        db.session.flush()

        # Always instantiate a Picado-Lopez Blood Loss evaluation
        pre_op_hb = float(data.get('pre_op_hb', 0)) if data.get('pre_op_hb') else 0.0
        post_op_hb = float(data.get('post_op_hb', 0)) if data.get('post_op_hb') else 0.0
        patient_weight_kg = float(data.get('patient_weight_kg', 0)) if data.get('patient_weight_kg') else 0.0
        
        blood_loss = PicadoLopezBloodLoss(
            patient=patient,
            visit=AssessmentInterval.BASELINE,
            pre_op_hb=pre_op_hb,
            post_op_hb=post_op_hb,
            patient_weight_kg=patient_weight_kg
        )
        db.session.add(blood_loss)

        # Handle Baseline Clinical Scores depending on region
        if fracture_region == FractureRegion.UPPER_LIMB:
            dash_scores = {}
            has_dash = False
            for i in range(1, 31):
                val = data.get(f'dash_item_{i}')
                if val is not None and val != '':
                    dash_scores[f'item_{i}'] = int(val)
                    has_dash = True
                else:
                    dash_scores[f'item_{i}'] = None
            if has_dash:
                dash_score = DashScore(
                    patient=patient,
                    visit=AssessmentInterval.BASELINE,
                    **dash_scores
                )
                db.session.add(dash_score)

        elif fracture_region == FractureRegion.LOWER_LIMB:
            lefs_scores = {}
            has_lefs = False
            for i in range(1, 21):
                val = data.get(f'lefs_item_{i}')
                if val is not None and val != '':
                    lefs_scores[f'item_{i}'] = int(val)
                    has_lefs = True
                else:
                    lefs_scores[f'item_{i}'] = None
            if has_lefs:
                lefs_score = LefsScore(
                    patient=patient,
                    visit=AssessmentInterval.BASELINE,
                    **lefs_scores
                )
                db.session.add(lefs_score)

        elif fracture_region in [FractureRegion.PELVIS, FractureRegion.ACETABULUM]:
            step_off_val = data.get('articular_step_off')
            gap_val = data.get('articular_gap')
            roof_angle_val = data.get('acetabular_roof_angle')
            congruency_val = data.get('joint_congruency')
            oa_progression_val = data.get('osteoarthritis_progression')

            if step_off_val or gap_val or roof_angle_val or congruency_val or oa_progression_val:
                joel_matta = JoelMattaScore(
                    patient=patient,
                    visit=AssessmentInterval.BASELINE,
                    articular_step_off=ArticularStepOff(step_off_val) if step_off_val else None,
                    articular_gap=ArticularGap(gap_val) if gap_val else None,
                    acetabular_roof_angle=AcetabularRoofAngle(roof_angle_val) if roof_angle_val else None,
                    joint_congruency=JointCongruency(congruency_val) if congruency_val else None,
                    osteoarthritis_progression=OsteoarthritisProgression(oa_progression_val) if oa_progression_val else None
                )
                db.session.add(joel_matta)

        db.session.commit()
        
        flash('Patient Case Record Form and clinical scores successfully registered.', 'success')

        if request.is_json:
            return jsonify({
                "status": "success",
                "message": "Patient Case Record Form created successfully.",
                "data": {
                    "patient_id": patient.id,
                    "cr_no": patient.cr_no,
                    "randomisation_no": patient.randomisation_no
                }
            }), 201
        else:
            return redirect(url_for('periarticular_rct.patient_detail', patient_id=patient.id))

    except TypeError:
        message = "Invalid type for input parameters."
        if request.is_json:
            return jsonify({"status": "error", "message": message}), 400
        flash(message, "danger")
        return render_template('add_patient.html', error=message)
    except ValueError as ve:
        message = f"Data error: {str(ve)}"
        if request.is_json:
            return jsonify({"status": "error", "message": message}), 400
        flash(message, "danger")
        return render_template('add_patient.html', error=message)
    except Exception as e:
        db.session.rollback()
        # Handle unique constraint violations
        if "UNIQUE constraint failed" in str(e) or "duplicate key" in str(e):
            message = "A patient with this CR Number or Randomisation Number already exists."
            if request.is_json:
                return jsonify({"status": "error", "message": message}), 409
            flash(message, "danger")
            return render_template('add_patient.html', error=message)
        
        if request.is_json:
            return jsonify({"status": "error", "message": str(e)}), 500
        flash(str(e), "danger")
        return render_template('add_patient.html', error=str(e))


@periarticular_rct_bp.route('/patients/new', methods=['GET'])
def add_patient_form():
    """
    Renders the Add New Patient Case Record Form (CRF).
    """
    return render_template('add_patient.html')


@periarticular_rct_bp.route('/patient/<int:patient_id>', methods=['GET'])
def patient_detail(patient_id):
    """
    Renders the Patient Detail Profile page.
    Queries the patient by ID and pre-fetches outcome scores.
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    return render_template('patient_detail.html', patient=patient)


@periarticular_rct_bp.route('/patient/<int:patient_id>/download-model', methods=['GET'])
def download_model(patient_id):
    """
    Serves the custom 3D model file for download.
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    if not patient.custom_fabricated_model_path:
        flash("No model uploaded for this patient.", "warning")
        return redirect(url_for('periarticular_rct.patient_detail', patient_id=patient_id))
    
    import os
    upload_dir = current_app.config.get('CUSTOM_MODELS_UPLOAD_FOLDER')
    if not upload_dir:
        upload_dir = os.path.join(current_app.root_path, 'uploads', 'models')
    
    filename = os.path.basename(patient.custom_fabricated_model_path)
    return send_from_directory(upload_dir, filename, as_attachment=True)


@periarticular_rct_bp.route('/patients/<int:patient_id>/dash', methods=['POST'])
def add_dash_score(patient_id):
    """
    Submits a DASH assessment for a specific patient.
    JSON Payload structure:
    {
        "visit": "6 Weeks",
        "item_1": 2, "item_2": 3, ..., "item_30": None (if missing)
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        # Resolve visit interval enum
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        # Collect the 30 score items from the payload
        item_scores = {}
        for i in range(1, 31):
            val = data.get(f'item_{i}')
            if val is not None:
                val = int(val)
            item_scores[f'item_{i}'] = val

        dash_score = DashScore(
            patient=patient,
            visit=visit,
            **item_scores
        )

        # Trigger calculated score property check
        calculated_val = dash_score.calculated_score

        db.session.add(dash_score)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "DASH score recorded.",
            "data": {
                "score_record_id": dash_score.id,
                "patient_id": dash_score.patient_id,
                "visit": dash_score.visit.value,
                "calculated_score": calculated_val,
                "is_complete_score": calculated_val is not None
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid score input: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/lefs', methods=['POST'])
def add_lefs_score(patient_id):
    """
    Submits a LEFS assessment for a specific patient.
    JSON Payload structure:
    {
        "visit": "6 Weeks",
        "item_1": 4, "item_2": 3, ..., "item_20": 4
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        # Collect 20 items
        item_scores = {}
        for i in range(1, 21):
            val = data.get(f'item_{i}')
            if val is not None:
                val = int(val)
            item_scores[f'item_{i}'] = val

        lefs_score = LefsScore(
            patient=patient,
            visit=visit,
            **item_scores
        )

        calculated_val = lefs_score.calculated_score

        db.session.add(lefs_score)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "LEFS score recorded.",
            "data": {
                "score_record_id": lefs_score.id,
                "patient_id": lefs_score.patient_id,
                "visit": lefs_score.visit.value,
                "calculated_score": calculated_val,
                "is_complete_score": calculated_val is not None
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid score input: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/joel-matta', methods=['POST'])
def add_joel_matta_score(patient_id):
    """
    Submits a Joel Matta pelvic radiographic evaluation.
    JSON Payload structure:
    {
        "visit": "6 Months",
        "articular_step_off": "<=1mm",
        "articular_gap": "0mm",
        "acetabular_roof_angle": "10-15",
        "joint_congruency": "Congruent",
        "osteoarthritis_progression": "None"
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        # Resolve Enums
        visit = AssessmentInterval(data.get('visit', 'Baseline'))
        step_off = ArticularStepOff(data.get('articular_step_off'))
        gap = ArticularGap(data.get('articular_gap'))
        roof_angle = AcetabularRoofAngle(data.get('acetabular_roof_angle'))
        congruency = JointCongruency(data.get('joint_congruency'))
        oa_progression = OsteoarthritisProgression(data.get('osteoarthritis_progression'))

        record = JoelMattaScore(
            patient=patient,
            visit=visit,
            articular_step_off=step_off,
            articular_gap=gap,
            acetabular_roof_angle=roof_angle,
            joint_congruency=congruency,
            osteoarthritis_progression=oa_progression
        )

        db.session.add(record)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Joel Matta pelvic evaluation recorded successfully.",
            "data": {
                "score_record_id": record.id,
                "patient_id": record.patient_id,
                "visit": record.visit.value
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid classification choice: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/blood-loss', methods=['POST'])
def add_blood_loss_record(patient_id):
    """
    Submits a Picado-Lopez blood loss evaluation.
    JSON Payload structure:
    {
        "visit": "Baseline",
        "pre_op_hb": 14.2,
        "post_op_hb": 11.5,
        "patient_weight_kg": 75.5
    }
    """
    patient = db.get_or_404(PatientCRF, patient_id)
    data = request.get_json() or {}

    try:
        try:
            visit = AssessmentInterval(data.get('visit', 'Baseline'))
        except ValueError:
            return jsonify({
                "status": "error", 
                "message": f"Invalid visit type. Must be one of: {[e.value for e in AssessmentInterval]}"
            }), 400

        pre_op_hb = float(data.get('pre_op_hb', 0))
        post_op_hb = float(data.get('post_op_hb', 0))
        patient_weight_kg = float(data.get('patient_weight_kg', 0))

        record = PicadoLopezBloodLoss(
            patient=patient,
            visit=visit,
            pre_op_hb=pre_op_hb,
            post_op_hb=post_op_hb,
            patient_weight_kg=patient_weight_kg
        )

        estimated_loss = record.estimated_blood_loss

        db.session.add(record)
        db.session.commit()

        return jsonify({
            "status": "success",
            "message": "Blood loss evaluation recorded successfully.",
            "data": {
                "record_id": record.id,
                "patient_id": record.patient_id,
                "visit": record.visit.value,
                "estimated_blood_loss_ml": estimated_loss
            }
        }), 201

    except ValueError as ve:
        return jsonify({"status": "error", "message": f"Invalid numerical format: {str(ve)}"}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "message": str(e)}), 500


@periarticular_rct_bp.route('/patients/<int:patient_id>/summary', methods=['GET'])
def get_patient_summary(patient_id):
    """
    Fetches the patient CRF along with all completed assessments over time.
    """
    patient = db.get_or_404(PatientCRF, patient_id)

    dash_records = [{
        "visit": d.visit.value,
        "date": d.date_completed.isoformat(),
        "calculated_score": d.calculated_score
    } for d in patient.dash_scores]

    lefs_records = [{
        "visit": l.visit.value,
        "date": l.date_completed.isoformat(),
        "calculated_score": l.calculated_score
    } for l in patient.lefs_scores]

    joel_matta_records = [{
        "visit": j.visit.value,
        "date": j.date_completed.isoformat(),
        "findings": {
            "step_off": j.articular_step_off.value,
            "gap": j.articular_gap.value,
            "roof_angle": j.acetabular_roof_angle.value,
            "congruency": j.joint_congruency.value,
            "osteoarthritis_progression": j.osteoarthritis_progression.value
        }
    } for j in patient.joel_matta_scores]

    blood_loss_records = [{
        "visit": b.visit.value,
        "date": b.date_completed.isoformat(),
        "pre_op_hb": b.pre_op_hb,
        "post_op_hb": b.post_op_hb,
        "weight_kg": b.patient_weight_kg,
        "estimated_blood_loss_ml": b.estimated_blood_loss
    } for b in patient.blood_loss_records]

    return jsonify({
        "status": "success",
        "data": {
            "patient": {
                "id": patient.id,
                "name": patient.name,
                "cr_no": patient.cr_no,
                "randomisation_no": patient.randomisation_no,
                "age": patient.age,
                "gender": patient.gender.value,
                "diagnosis": patient.diagnosis,
                "fracture_region": patient.fracture_region.value,
                "mechanism_of_injury": patient.mechanism_of_injury,
                "treatment": patient.treatment,
                "created_at": patient.created_at.isoformat()
            },
            "assessments": {
                "dash_scores": dash_records,
                "lefs_scores": lefs_records,
                "joel_matta": joel_matta_records,
                "estimated_blood_loss": blood_loss_records
            }
        }
    }), 200


@periarticular_rct_bp.route('/dashboard', methods=['GET'])
def patient_dashboard():
    """
    Renders the clinical trial dashboard displaying the patient overview table.
    """
    patients = PatientCRF.query.all()
    return render_template('dashboard.html', patients=patients)
