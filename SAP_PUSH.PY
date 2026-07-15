*&---------------------------------------------------------------------*
*& Report ZHR_READ_API
*&---------------------------------------------------------------------*
*&
*&---------------------------------------------------------------------*
REPORT zhr_read_api.

*HTTP Client Abstraction
DATA  : lo_http_client  TYPE REF TO if_http_client,
        lo_http_request TYPE REF TO if_http_entity,
        lo_part         TYPE REF TO if_http_entity,
        lv_response     TYPE string,
        ls_json         TYPE string,
        lv_date         TYPE string,
        lv_shift        TYPE string,
        lr_data         TYPE REF TO data.

DATA: gt_table TYPE STANDARD TABLE OF zstt_biometrics.

*Data variables for storing response in xstring and string
DATA : lv_xstring   TYPE xstring,
       lv_string    TYPE string,
       lv_node_name TYPE string,
       lv_timestamp TYPE timestamp,
       lv_check     TYPE flag.

DATA: ut_table     TYPE STANDARD TABLE OF ztt_biometrics,
      ut_log_table TYPE STANDARD TABLE OF ztbiometrics_log.

FIELD-SYMBOLS: <data>        TYPE data,
               <data1>       TYPE data,
               <results>     TYPE any,
               <field>       TYPE any,
               <field_value> TYPE any,
               <table>       TYPE ANY TABLE,
               <table1>      TYPE ANY TABLE.

PARAMETERS:p_date  TYPE datum OBLIGATORY,
           p_shift TYPE zshift_id OBLIGATORY,
           p_werks TYPE werks_d OBLIGATORY.

CLEAR : lv_xstring, lv_string, lv_node_name.

*Pass the URL to get Data
CASE p_werks.
  WHEN 'SHJM'.  "Hastings
    lv_string = |http://45.127.101.16:5023/api/application/SAPGetAttendance|.
  WHEN 'SGJM'.  "Gondalpara
    lv_string = |http://45.127.101.16:5029/api/application/SAPGetAttendance|.
  WHEN 'MIJM'.  "India
    lv_string = |http://45.127.101.16:5032/api/application/SAPGetAttendance|.
  WHEN 'SSKT'.  "Shaktigarh
    lv_string = |http://45.127.101.16:5030/api/application/SAPGetAttendance|.
  WHEN OTHERS.
    MESSAGE 'Plant not relevant' TYPE 'I'.
    lv_check = abap_true.
ENDCASE.

*Hastings:        http://45.127.101.16:5023
*Gondalpara:      http://45.127.101.16:5029
*India:           http://45.127.101.16:5032
*Shaktigarh:      http://45.127.101.16:5030

CHECK lv_check IS INITIAL.

*Creation of New IF_HTTP_Client Object
cl_http_client=>create_by_url(
  EXPORTING
    url                = lv_string
  IMPORTING
    client             = lo_http_client
  EXCEPTIONS
    argument_not_found = 1
    plugin_not_active  = 2
    internal_error     = 3
).

IF sy-subrc IS NOT INITIAL.
* Handle errors
ENDIF.

CALL METHOD lo_http_client->request->set_method( if_http_request=>co_request_method_post ).

CALL METHOD lo_http_client->request->set_header_field
  EXPORTING
    name  = 'Accept'
    value = '*/*'.

CALL METHOD lo_http_client->request->set_header_field
  EXPORTING
    name  = 'Connection'
    value = 'keep-alive'.

CALL METHOD lo_http_client->request->set_header_field
  EXPORTING
    name  = 'Accept-Encoding'
    value = 'gzip, deflate, br'.

CALL METHOD lo_http_client->request->set_header_field
  EXPORTING
    name  = 'Content-Type'
    value = 'multipart/form-data'.

lo_part = lo_http_client->request->if_http_entity~add_multipart( ).

CALL METHOD lo_part->set_header_field
  EXPORTING
    name  = 'content-disposition'
    value = 'form-data;name="WDate"'.

CONCATENATE p_date+6(2) '/' p_date+4(2) '/' p_date+0(4) INTO lv_date.
lv_shift = p_shift.
TRANSLATE lv_shift TO UPPER CASE.

CALL METHOD lo_part->append_cdata
  EXPORTING
*   DATA = '02/12/2021'.
    data = lv_date.

lo_part = lo_http_client->request->if_http_entity~add_multipart( ).

CALL METHOD lo_part->set_header_field
  EXPORTING
    name  = 'content-disposition'
    value = 'form-data;name="WShift"'.

CALL METHOD lo_part->append_cdata
  EXPORTING
*   DATA = 'A1'.
    data = lv_shift.

CLEAR  lv_response.
lo_http_request = lo_http_client->request.

CALL METHOD lo_http_client->send(
  EXPORTING
    timeout                    = 15
  EXCEPTIONS
    http_communication_failure = 1
    http_invalid_state         = 2
    http_processing_failed     = 3
    OTHERS                     = 4 ).

CALL METHOD lo_http_client->receive(
  EXCEPTIONS
    http_communication_failure = 1
    http_invalid_state         = 2
    http_processing_failed     = 3
    OTHERS                     = 4 ).

*response

DATA(lo_res) = lo_http_client->response.

lv_response = lo_http_client->response->get_cdata( ).

CALL METHOD /ui2/cl_json=>deserialize
  EXPORTING
    json         = lv_response
    pretty_name  = /ui2/cl_json=>pretty_mode-user
    assoc_arrays = abap_true
  CHANGING
    data         = lr_data.

IF lr_data IS BOUND.
  ASSIGN lr_data->* TO <data>.
  ASSIGN COMPONENT 'ResultObject' OF STRUCTURE <data> TO <results>.
  ASSIGN <results>->* TO <table>.
ENDIF.

LOOP AT <table> ASSIGNING FIELD-SYMBOL(<fs_data>).

  IF <fs_data> IS NOT INITIAL.

    APPEND INITIAL LINE TO gt_table ASSIGNING FIELD-SYMBOL(<fs_table>).

    ASSIGN <fs_data>->* TO <data1>.
    IF <data1> IS ASSIGNED.

      <fs_table>-werks = p_werks.

      ASSIGN COMPONENT 'ID' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-id = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'ENTRY_ID' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-entry_id = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'ATTENTYPE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-attentype = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'DATE_TIME' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-date_time = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'SHIFT_ID' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-shift_id = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'WSHIFT' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-wshift = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'EMP_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-emp_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'EMP_NAME' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-emp_name = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'DEPT_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-dept_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'OCP_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-ocp_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH1_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch1_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH2_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch2_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH3_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch3_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH4_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch4_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH5_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch5_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'MCH6_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-mch6_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'JOB1_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-job1_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'JOB2_CODE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-job2_code = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'WORK_TYPE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-work_type = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'USER_ID' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-user_id = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'UNIT' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-unit = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'ACTUALIMAGE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-actualimage = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'IMAGEURL' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-imageurl = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'SHIFT_HR' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        MOVE <field_value> TO <fs_table>-shift_hr.
*        <FS_TABLE>-SHIFT_HR = <FIELD_VALUE>.
      ENDIF.

      ASSIGN COMPONENT 'WORK_HR' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-work_hr = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'GATEPASS_HR' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-gatepass_hr = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'NIGHT_HR' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-night_hr = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'ISMANUAL' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-ismanual = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'WDATE' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-wdate = <field_value>.
      ENDIF.

      ASSIGN COMPONENT 'WTIME' OF STRUCTURE <data1> TO <field>.
      IF <field> IS ASSIGNED AND <field> IS NOT INITIAL.
        lr_data = <field>.
        ASSIGN lr_data->* TO <field_value>.
        <fs_table>-wtime = <field_value>.
      ENDIF.

    ENDIF.

  ENDIF.

ENDLOOP.

GET TIME STAMP FIELD lv_timestamp.

LOOP AT gt_table ASSIGNING FIELD-SYMBOL(<fs_table3>).
  APPEND INITIAL LINE TO ut_table ASSIGNING FIELD-SYMBOL(<fs_table4>).
  MOVE-CORRESPONDING <fs_table3> TO <fs_table4>.
  CLEAR: <fs_table4>-wdate, <fs_table4>-wtime.
  CONCATENATE <fs_table3>-wdate+6(4)
                <fs_table3>-wdate+3(2)
                <fs_table3>-wdate+0(2)
                INTO <fs_table4>-wdate.
  CONCATENATE <fs_table3>-wtime+0(2)
              <fs_table3>-wtime+3(2)
              '00'
              INTO <fs_table4>-wtime.
  <fs_table4>-mandt = sy-mandt.
  <fs_table4>-entry_date = <fs_table4>-wdate.
  MOVE <fs_table3>-emp_code TO <fs_table4>-ecode.

  APPEND INITIAL LINE TO ut_log_table ASSIGNING FIELD-SYMBOL(<fs_log>).
  MOVE-CORRESPONDING <fs_table3> TO <fs_log>.
  <fs_log>-mandt      = sy-mandt.
  <fs_log>-time_stamp = lv_timestamp.
  <fs_log>-entry_date = <fs_table3>-wdate.
  <fs_log>-department = <fs_table4>-dept_code.
  <fs_log>-shift      = <fs_table4>-shift_id.

ENDLOOP.

*DATA: SALV_TABLE   TYPE REF TO   CL_SALV_TABLE,
*      SALV_TOOLBAR TYPE REF TO CL_SALV_FUNCTIONS_LIST.
*
*CALL METHOD CL_SALV_TABLE=>FACTORY
*  EXPORTING
*    LIST_DISPLAY = IF_SALV_C_BOOL_SAP=>FALSE
*  IMPORTING
*    R_SALV_TABLE = SALV_TABLE
*  CHANGING
*    T_TABLE      = UT_TABLE.
*
*SALV_TABLE->DISPLAY( ).
*
*BREAK-POINT.

IF ut_table IS NOT INITIAL.

  MODIFY ztt_biometrics FROM TABLE ut_table.
  MODIFY ztbiometrics_log FROM TABLE ut_log_table.

  PERFORM update_cfn_fac_recg.

ENDIF.

*BREAK-POINT.

*WRITE LV_RESPONSE.
*&---------------------------------------------------------------------*
*& Form UPDATE_CFN_FAC_RECG
*&---------------------------------------------------------------------*
*& text
*&---------------------------------------------------------------------*
*& -->  p1        text
*& <--  p2        text
*&---------------------------------------------------------------------*
FORM update_cfn_fac_recg.

  DATA : lt_final TYPE TABLE OF zcfn_fac_recg,
         ls_final TYPE zcfn_fac_recg.

  TYPES : BEGIN OF ty_ecode,
            ecode TYPE sysid,
          END OF ty_ecode.

  DATA : lt_ecode TYPE TABLE OF ty_ecode,
         ls_ecode TYPE ty_ecode.

  DATA : strlen TYPE i.

  SELECT * FROM ztt_biometrics INTO TABLE @DATA(lt_attendance) WHERE processed = ''.


  LOOP AT lt_attendance INTO DATA(ls_att).
    CLEAR : ls_ecode.
    ls_ecode-ecode = ls_att-ecode.
    APPEND ls_ecode TO lt_ecode.
  ENDLOOP.

  SORT lt_ecode BY ecode.
  DELETE ADJACENT DUPLICATES FROM lt_ecode COMPARING ecode.
  IF lt_ecode IS NOT INITIAL.
    SELECT pernr, usrid FROM pa0105 INTO TABLE @DATA(lt_pa0105)
      FOR ALL ENTRIES IN @lt_ecode
      WHERE usrid = @lt_ecode-ecode.
    IF sy-subrc IS INITIAL.
      SORT lt_pa0105 BY usrid.
    ENDIF.
  ENDIF.

*  IF SY-SUBRC IS INITIAL.
  LOOP AT lt_attendance ASSIGNING FIELD-SYMBOL(<lfs_att>).
    CLEAR ls_final.
    ls_final-werks            = <lfs_att>-werks.
    ls_final-entry_date       = <lfs_att>-wdate.
    ls_final-department       = <lfs_att>-dept_code.
    ls_final-shift            = <lfs_att>-shift_id.
    ls_final-legacy_operator  = <lfs_att>-ecode.
    READ TABLE lt_pa0105 INTO DATA(ls_pa0105) WITH KEY usrid = <lfs_att>-ecode BINARY SEARCH.
    IF sy-subrc IS INITIAL.
      ls_final-operator         = ls_pa0105-pernr.
    ENDIF.
    IF <lfs_att>-mch1_code <> '-1'.
      ls_final-machine          = <lfs_att>-mch1_code.
    ENDIF.
    IF <lfs_att>-mch2_code <> '-1'.
      ls_final-machine1         = <lfs_att>-mch2_code.
    ENDIF.
    IF <lfs_att>-mch3_code <> '-1'.
      ls_final-machine2         = <lfs_att>-mch3_code.
    ENDIF.
    IF <lfs_att>-mch4_code <> '-1'.
      ls_final-machine3         = <lfs_att>-mch4_code.
    ENDIF.
    IF <lfs_att>-mch5_code <> '-1'.
      ls_final-machine4         = <lfs_att>-mch5_code.
    ENDIF.
    IF <lfs_att>-mch6_code <> '-1'.
      ls_final-machine5         = <lfs_att>-mch6_code.
    ENDIF.
    ls_final-occupation       = <lfs_att>-ocp_code.
    ls_final-working_hours    = <lfs_att>-work_hr.
    ls_final-break_hours      = <lfs_att>-night_hr.
    IF <lfs_att>-job1_code <> '-1'.
      ls_final-job_code1        = <lfs_att>-job1_code.
    ENDIF.
    IF <lfs_att>-job2_code <> '-1'.
      ls_final-job_code2        = <lfs_att>-job2_code.
    ENDIF.
    IF <lfs_att>-work_type IS NOT INITIAL.
      ls_final-outsider = <lfs_att>-work_type+0(1).
    ENDIF.

    CASE ls_final-department.
      WHEN '06'.
        IF ls_final-machine IS NOT INITIAL.
          strlen = strlen( ls_final-machine ).
          IF strlen GE 2.
            SHIFT ls_final-machine BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine INTO ls_final-machine.
          ENDIF.
          CLEAR strlen.
        ENDIF.
        IF ls_final-machine1 IS NOT INITIAL.
          strlen = strlen( ls_final-machine1 ).
          IF strlen GE 2.
            SHIFT ls_final-machine1 BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine1 INTO ls_final-machine1.
          ENDIF.
          CLEAR strlen.
        ENDIF.
        IF ls_final-machine2 IS NOT INITIAL.
          strlen = strlen( ls_final-machine2 ).
          IF strlen GE 2.
            SHIFT ls_final-machine2 BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine2 INTO ls_final-machine2.
          ENDIF.
          CLEAR strlen.
        ENDIF.
        IF ls_final-machine3 IS NOT INITIAL.
          strlen = strlen( ls_final-machine3 ).
          IF strlen GE 2.
            SHIFT ls_final-machine3 BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine3 INTO ls_final-machine3.
          ENDIF.
          CLEAR strlen.
        ENDIF.
        IF ls_final-machine4 IS NOT INITIAL.
          strlen = strlen( ls_final-machine4 ).
          IF strlen GE 2.
            SHIFT ls_final-machine4 BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine4 INTO ls_final-machine4.
          ENDIF.
          CLEAR strlen.
        ENDIF.
        IF ls_final-machine5 IS NOT INITIAL.
          strlen = strlen( ls_final-machine5 ).
          IF strlen GE 2.
            SHIFT ls_final-machine5 BY 2 PLACES LEFT IN CHARACTER MODE.
            CONCATENATE '05' ls_final-machine5 INTO ls_final-machine5.
          ENDIF.
          CLEAR strlen.
        ENDIF.
      WHEN OTHERS.
    ENDCASE.

    APPEND ls_final TO lt_final.
    <lfs_att>-processed = abap_true.

  ENDLOOP.

***Update Interim Table where Interim is posted before Attendance
  IF p_werks = 'SHJM' OR p_werks = 'MIJM' OR p_werks = 'SGJM'.
    DATA(lv_shift) = SWITCH zshift_id( p_shift
                                       WHEN 'A1' OR 'A2' THEN 'A'
                                       WHEN 'B1' OR 'B2' THEN 'B'
                                       WHEN 'C' THEN 'C' ).
  ELSEIF p_werks = 'SSKT'.
    lv_shift = SWITCH zshift_id( p_shift
                                 WHEN 'A' THEN 'A'
                                 WHEN 'B' THEN 'B'
                                 WHEN 'C' THEN 'C' ).
  ENDIF.

  IF lv_shift IS NOT INITIAL.
    DATA lt_interim_w TYPE STANDARD TABLE OF zcfn_interim_w WITH NON-UNIQUE SORTED KEY key COMPONENTS legacy_operator.

    SELECT * FROM zcfn_interim_w
    WHERE werks = @p_werks
    AND entry_date = @p_date
    AND shift = @lv_shift
    AND spin_machine1 IS INITIAL
    AND spin_machine2 IS INITIAL
    AND spin_machine3 IS INITIAL
    AND spin_machine4 IS INITIAL
    AND department = '06'
    INTO TABLE @lt_interim_w.
    IF sy-subrc = 0.
      LOOP AT lt_final ASSIGNING FIELD-SYMBOL(<fs_final>) WHERE department = '06'.
        READ TABLE lt_interim_w ASSIGNING FIELD-SYMBOL(<fs_interim>) WITH TABLE KEY key COMPONENTS legacy_operator = <fs_final>-legacy_operator.
        IF sy-subrc = 0.
          <fs_interim>-spin_machine1 = <fs_final>-machine.
          <fs_interim>-spin_machine2 = <fs_final>-machine1.
          <fs_interim>-spin_machine3 = <fs_final>-machine2.
          <fs_interim>-spin_machine4 = <fs_final>-machine3.
        ENDIF.
      ENDLOOP.
      MODIFY zcfn_interim_w FROM TABLE lt_interim_w.
    ENDIF.
  ENDIF.
***End of Update

  IF lt_attendance IS NOT INITIAL.
    MODIFY zcfn_fac_recg FROM TABLE lt_final.
    MODIFY ztt_biometrics FROM TABLE lt_attendance.
    IF sy-subrc = 0.
      COMMIT WORK AND WAIT.
      MESSAGE 'Data updated successfully' TYPE 'I'.
      LEAVE TO CURRENT TRANSACTION.
    ENDIF.
  ENDIF.

*  ENDIF.

ENDFORM.