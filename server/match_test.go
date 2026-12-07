package main

import (
	"bytes"
	"encoding/json"
	"testing"
)

// The client sends the log and the checksums as btoa() strings; encoding/json reads them as []byte.
func TestAnUploadBodyDecodesItsBase64(t *testing.T) {
	var in result
	body := `{"winner":1,"endFrame":60,"chars":[0,1],"inputLog":"VU5JVg==","checksums":"AQAAAA=="}`
	if err := json.Unmarshal([]byte(body), &in); err != nil {
		t.Fatal(err)
	}
	s, err := in.decode()
	if err != nil || !bytes.Equal(s.inputLog, []byte("UNIV")) || !bytes.Equal(s.checksums, []byte{1, 0, 0, 0}) {
		t.Fatalf("got %q %v, %v", s.inputLog, s.checksums, err)
	}

	for _, bad := range []string{
		`{"winner":1,"endFrame":60,"inputLog":"","checksums":""}`,             // no log
		`{"winner":1,"endFrame":60,"inputLog":"VU5JVg==","checksums":"AQ=="}`, // half a uint32
	} {
		var in result
		if err := json.Unmarshal([]byte(bad), &in); err != nil {
			t.Fatal(err)
		}
		if _, err := in.decode(); err == nil {
			t.Errorf("%s decoded", bad)
		}
	}
	if err := json.Unmarshal([]byte(`{"inputLog":"not base64!"}`), &in); err == nil {
		t.Error("a log that is not base64 decoded")
	}
}
